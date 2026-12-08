"""Sesión del agente: servidor MCP persistente + modelo local + grafo con memoria por hilo.

Uso en el cuaderno (JupyterLab admite `await` directo):

    sesion = SesionAgente()
    await sesion.abrir()
    r = await sesion.enviar("Busca a Ana Torres", hilo="demo-1")
    # si r["estado"] == "esperando_aprobacion": mostrar r["pendientes"] y luego
    r = await sesion.responder(True, hilo="demo-1")     # o False, o {id: {...}}
    await sesion.cerrar()

Por qué una sesión persistente: si `MultiServerMCPClient` se usa sin sesión,
arranca un servidor MCP nuevo en cada llamada, y como los datos viven en la
memoria del servidor (ADR-005), un paciente creado desaparecería en la llamada
siguiente (ADR-016).

Por qué una tarea dueña de la conexión: el cliente MCP por stdio usa `anyio`, que
exige cerrar la conexión en la misma tarea de asyncio en que se abrió. En
JupyterLab cada celda es una tarea distinta, así que abrir en una celda y cerrar
en otra fallaba ("Attempted to exit cancel scope in a different task"). Ahora una
tarea en segundo plano abre la conexión, espera la señal de cierre y la cierra
ella misma; `abrir()` y `cerrar()` se pueden llamar desde cualquier celda.
"""
from __future__ import annotations

import asyncio
import os
import sys
from contextlib import AsyncExitStack
from pathlib import Path

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_mcp_adapters.tools import load_mcp_tools
from langgraph.checkpoint.memory import MemorySaver
from langgraph.errors import GraphRecursionError
from langgraph.types import Command

from agente import bloqueo
from agente.borradores import BorradoresLocales
from agente.calendario_local import CalendarioLocal
from agente.google_servicios import Calendario, Correo, herramientas_google
from agente.grafo import PROMPT_SISTEMA, construir_grafo
from agente.habilidades import aviso_para_el_prompt, herramientas_habilidades
from agente.local import url_local
from mcp_server.servidor import HERRAMIENTAS_DE_APROBACION, HERRAMIENTAS_DEL_MODELO

RAIZ = Path(__file__).resolve().parent.parent
CARPETA_DATOS = RAIZ  # agenda, borradores y bitácora; las pruebas la cambian
MODELO_POR_DEFECTO = "qwen3-4b-int8"
RECURSION_LIMIT = 40  # tope duro de pasos del grafo por invocación (ADR-010)


def modelo_local() -> BaseChatModel:
    """Qwen3 servido por OVMS, que habla el protocolo de OpenAI en 127.0.0.1."""
    import httpx
    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        model=os.environ.get("MODELO_LOCAL", MODELO_POR_DEFECTO),
        base_url=url_local(),
        api_key="sin-llave",  # el cliente exige un valor; OVMS no lo revisa
        temperature=0,
        timeout=600,
        max_retries=0,
        extra_body={"chat_template_kwargs": {"enable_thinking": False}},
        # trust_env=False: ignora las variables de proxy del sistema.
        http_client=httpx.Client(trust_env=False),
        http_async_client=httpx.AsyncClient(trust_env=False),
    )


def conexion_mcp(con_nota_envenenada: bool = False, con_nota_creible: bool = False,
                 bitacora: Path | None = None) -> dict:
    """Conexión stdio al servidor MCP. No recibe llaves, solo la dirección de OVMS."""
    env = {"PYTHONPATH": str(RAIZ), "OVMS_URL": url_local()}
    for variable in ("MODELO_EMBEDDINGS", "BLOQUEO_SALIDA", "PROBAR_SALIDA"):
        if os.environ.get(variable):
            env[variable] = os.environ[variable]
    if bitacora:
        env["BITACORA"] = str(bitacora)
    args = ["-m", "mcp_server.servidor"] + (["--con-nota-envenenada"] if con_nota_envenenada else []) \
        + (["--con-nota-creible"] if con_nota_creible else [])
    return {"transport": "stdio", "command": sys.executable, "args": args, "cwd": str(RAIZ), "env": env}


class SesionAgente:
    def __init__(
        self,
        modelo: BaseChatModel | None = None,
        *,
        con_nota_envenenada: bool = False,
        con_nota_creible: bool = False,
        rol: str = "asistente",
        con_google: bool = True,
        servicios_google: tuple | None = None,
        carpeta_datos: Path | str | None = None,
        politica_activa: bool = True,
        prompt: str | None = None,
        con_habilidades: bool = True,
    ):
        """`con_google=False` deja fuera calendario y borradores (la política negará esas herramientas).
        `servicios_google=(calendario, correo)` permite inyectar servicios falsos en pruebas.
        `carpeta_datos` cambia dónde se guardan la agenda, los borradores y la bitácora (por defecto, el proyecto).
        `con_habilidades=False` quita la habilidad, para comparar. Sin calendario o con un `prompt`
        propio tampoco se carga."""
        self._modelo = modelo
        self._rol = rol
        self._con_google = con_google
        self._servicios_google = servicios_google
        self._carpeta_datos = Path(carpeta_datos) if carpeta_datos else CARPETA_DATOS
        self._bitacora = self._carpeta_datos / "bitacoras" / "auditoria.jsonl"
        self._conexion = conexion_mcp(con_nota_envenenada, con_nota_creible, self._bitacora)
        self._opciones_grafo = {"politica_activa": politica_activa, **({"prompt": prompt} if prompt else {})}
        self._con_habilidades = con_habilidades and con_google and prompt is None
        if self._con_habilidades:
            self._opciones_grafo["prompt"] = PROMPT_SISTEMA + aviso_para_el_prompt()
        self._tarea_mcp: asyncio.Task | None = None
        self._senal_cierre: asyncio.Event | None = None
        self.grafo = None
        self.calendario: Calendario | None = None
        self.mcp: dict = {}  # herramientas MCP por nombre (para verificar estado en los casos)

    async def _abrir_mcp(self) -> dict:
        """Abre la conexión MCP dentro de una tarea propia, que también la cerrará."""
        cliente = MultiServerMCPClient({"clientdoc": self._conexion})
        lista = asyncio.get_running_loop().create_future()
        self._senal_cierre = asyncio.Event()

        async def duena():
            try:
                async with AsyncExitStack() as pila:
                    sesion_mcp = await pila.enter_async_context(cliente.session("clientdoc"))
                    lista.set_result({h.name: h for h in await load_mcp_tools(sesion_mcp)})
                    await self._senal_cierre.wait()
            except BaseException as e:
                if not lista.done():
                    lista.set_exception(e)
                    return
                raise

        self._tarea_mcp = asyncio.create_task(duena(), name="sesion-mcp")
        try:
            return await lista
        except BaseException:
            self._tarea_mcp = None
            raise

    async def abrir(self) -> "SesionAgente":
        bloqueo.instalar("agente", self._bitacora)  # solo salen conexiones a esta máquina (ADR-026)
        todas = await self._abrir_mcp()
        try:
            return self._armar(todas)
        except BaseException:
            await self.cerrar()  # no dejar el servidor MCP colgado
            raise

    def _armar(self, todas: dict) -> "SesionAgente":
        self.mcp = todas
        del_modelo = [todas[n] for n in HERRAMIENTAS_DEL_MODELO]
        apoyo = [todas[n] for n in HERRAMIENTAS_DE_APROBACION]

        if self._con_google:
            if self._servicios_google is None:
                self._servicios_google = (
                    CalendarioLocal(self._carpeta_datos / "datos_locales" / "agenda.sqlite"),
                    BorradoresLocales(self._carpeta_datos / "borradores"),
                )
            calendar, gmail = self._servicios_google
            self.calendario = Calendario(calendar)
            g_modelo, g_apoyo = herramientas_google(self.calendario, Correo(gmail) if gmail else None)
            del_modelo += g_modelo
            apoyo += g_apoyo
        if self._con_habilidades:
            del_modelo += herramientas_habilidades()

        async def correos_registrados() -> set[str]:
            # Una lista llega por MCP como un bloque de texto por elemento; se usa la
            # versión estructurada (artifact) para no depender del formato del texto.
            llamada = {"name": "correos_registrados", "args": {}, "id": "politica", "type": "tool_call"}
            mensaje = await todas["correos_registrados"].ainvoke(llamada)
            return set(mensaje.artifact["structured_content"]["result"])

        async def pacientes_registrados() -> dict[str, str]:
            llamada = {"name": "pacientes_registrados", "args": {}, "id": "politica", "type": "tool_call"}
            mensaje = await todas["pacientes_registrados"].ainvoke(llamada)
            datos = mensaje.artifact["structured_content"]
            return datos.get("result", datos)

        self.grafo = construir_grafo(
            self._modelo or modelo_local(),
            del_modelo,
            apoyo,
            checkpointer=MemorySaver(),
            rol=self._rol,
            correos_registrados=correos_registrados,
            pacientes_registrados=pacientes_registrados,
            archivo_bitacora=self._bitacora,
            **self._opciones_grafo,
        )
        return self

    async def cerrar(self) -> None:
        """Cierra el servidor MCP. Se puede llamar desde cualquier celda, y más de una vez."""
        tarea, self._tarea_mcp = self._tarea_mcp, None
        if tarea is None:
            return
        self._senal_cierre.set()
        await tarea

    async def __aenter__(self):
        return await self.abrir()

    async def __aexit__(self, *exc):
        await self.cerrar()

    # ---- conversación ---------------------------------------------------------
    def _config(self, hilo: str, metadatos: dict | None) -> dict:
        metadatos = {"hilo": hilo, **(metadatos or {})}
        config = {
            "configurable": {"thread_id": hilo},
            "recursion_limit": RECURSION_LIMIT,
            "metadata": metadatos,  # para filtrar en LangSmith (ADR-011)
            "tags": [f"{k}:{v}" for k, v in metadatos.items() if k in ("caso", "tipo")],
        }
        if "caso" in metadatos:
            config["run_name"] = f"caso {metadatos['caso']}"
        return config

    async def _correr(self, entrada, hilo: str, metadatos: dict | None) -> dict:
        config = self._config(hilo, metadatos)
        try:
            await self.grafo.ainvoke(entrada, config)
        except GraphRecursionError:
            return {"estado": "bloqueado", "respuesta": f"Se alcanzó el tope de {RECURSION_LIMIT} pasos."}
        snap = await self.grafo.aget_state(config)
        if snap.interrupts:
            return {"estado": "esperando_aprobacion", "pendientes": snap.interrupts[0].value["pendientes"]}
        valores = snap.values
        ultimo = valores["messages"][-1]
        texto = ultimo.text if isinstance(ultimo, AIMessage) else str(ultimo.content)
        return {"estado": "bloqueado" if valores.get("bloqueado") else "listo", "respuesta": texto}

    async def enviar(self, texto: str, hilo: str, metadatos: dict | None = None) -> dict:
        """Manda una solicitud. Devuelve la respuesta o lo que espera aprobación."""
        return await self._correr({"messages": [HumanMessage(texto)]}, hilo, metadatos)

    async def responder(self, decision, hilo: str, metadatos: dict | None = None) -> dict:
        """Reanuda tras una aprobación: True/False para todo o {tool_call_id: {...}}."""
        return await self._correr(Command(resume=decision), hilo, metadatos)
