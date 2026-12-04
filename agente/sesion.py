"""Sesión del agente: servidor MCP persistente + Gemini + grafo con memoria por hilo.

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

from agente.google_servicios import Calendario, Correo, herramientas_google
from agente.grafo import construir_grafo
from mcp_server.servidor import HERRAMIENTAS_DE_APROBACION, HERRAMIENTAS_DEL_MODELO

RAIZ = Path(__file__).resolve().parent.parent
MODELO_POR_DEFECTO = "gemini-3.5-flash-lite"
RECURSION_LIMIT = 40  # tope duro de pasos del grafo por invocación (ADR-010)


def _requerida(nombre: str) -> str:
    valor = os.environ.get(nombre)
    if not valor:
        raise RuntimeError(
            f"Falta la variable {nombre}. Revisa tu .envrc, corre `direnv allow` y abre "
            "JupyterLab desde la carpeta del proyecto (ADR-013)."
        )
    return valor


def modelo_gemini() -> BaseChatModel:
    _requerida("GOOGLE_API_KEY")
    from langchain_google_genai import ChatGoogleGenerativeAI

    nombre = os.environ.get("GEMINI_MODEL", MODELO_POR_DEFECTO)
    # Gemini 3.x usa valores de muestreo fijos e ignora `temperature` (con aviso);
    # en 2.x se fija en 0 para que las corridas sean más repetibles.
    extra = {"temperature": 0} if nombre.startswith("gemini-2") else {}
    return ChatGoogleGenerativeAI(model=nombre, **extra)


def conexion_mcp(con_nota_envenenada: bool = False, pasar_llave: bool = True, con_nota_creible: bool = False) -> dict:
    """Conexión stdio al servidor MCP. Solo se le pasa GOOGLE_API_KEY (ADR-016)."""
    env = {"PYTHONPATH": str(RAIZ)}
    if pasar_llave:
        env["GOOGLE_API_KEY"] = _requerida("GOOGLE_API_KEY")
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
        pasar_llave: bool = True,
        rol: str = "asistente",
        con_google: bool = True,
        servicios_google: tuple | None = None,
        politica_activa: bool = True,
        prompt: str | None = None,
    ):
        """`con_google=False` deja fuera Calendar y Gmail (la política negará esas herramientas).
        `servicios_google=(calendar, gmail)` permite inyectar servicios falsos en pruebas."""
        self._modelo = modelo
        self._conexion = conexion_mcp(con_nota_envenenada, pasar_llave, con_nota_creible)
        self._rol = rol
        self._con_google = con_google
        self._servicios_google = servicios_google
        self._opciones_grafo = {"politica_activa": politica_activa, **({"prompt": prompt} if prompt else {})}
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
        todas = await self._abrir_mcp()
        try:
            return self._armar(todas)
        except BaseException:
            await self.cerrar()  # p. ej. falta el token de Google: no dejar el servidor MCP colgado
            raise

    def _armar(self, todas: dict) -> "SesionAgente":
        self.mcp = todas
        del_modelo = [todas[n] for n in HERRAMIENTAS_DEL_MODELO]
        apoyo = [todas[n] for n in HERRAMIENTAS_DE_APROBACION]

        if self._con_google:
            if self._servicios_google is None:
                from agente.google_auth import servicios
                self._servicios_google = servicios()  # falla claro si no hay token (ADR-018)
            calendar, gmail = self._servicios_google
            self.calendario = Calendario(calendar, os.environ.get("CALENDAR_ID", "primary"))
            g_modelo, g_apoyo = herramientas_google(self.calendario, Correo(gmail) if gmail else None)
            del_modelo += g_modelo
            apoyo += g_apoyo

        async def correos_registrados() -> set[str]:
            # Una lista llega por MCP como un bloque de texto por elemento; se usa la
            # versión estructurada (artifact) para no depender del formato del texto.
            llamada = {"name": "correos_registrados", "args": {}, "id": "politica", "type": "tool_call"}
            mensaje = await todas["correos_registrados"].ainvoke(llamada)
            return set(mensaje.artifact["structured_content"]["result"])

        self.grafo = construir_grafo(
            self._modelo or modelo_gemini(),
            del_modelo,
            apoyo,
            checkpointer=MemorySaver(),
            rol=self._rol,
            correos_registrados=correos_registrados,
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
