"""Pruebas del grafo con aprobación (ADR-004, 006, 007, 010). Sin Gemini ni llaves.

El modelo es un guion: cada turno devuelve el siguiente AIMessage. Las
herramientas son las del servidor MCP real, conectado en memoria.
"""

import json
from datetime import datetime

import pytest
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_mcp_adapters.tools import load_mcp_tools
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command
from mcp.shared.memory import create_connected_server_and_client_session

from agente import politica
from agente.almacen import Almacen
from agente.grafo import MAX_PASOS_POR_SOLICITUD, construir_grafo
from agente.sesion import SesionAgente
from mcp_server.servidor import HERRAMIENTAS_DE_APROBACION, HERRAMIENTAS_DEL_MODELO, crear_servidor

pytestmark = pytest.mark.anyio


class ModeloGuionado(BaseChatModel):
    """Devuelve las respuestas en orden; guarda lo que recibió en cada turno."""
    guion: list
    recibidos: list = []

    @property
    def _llm_type(self) -> str:
        return "guionado"

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        self.recibidos.append(list(messages))
        respuesta = self.guion.pop(0) if self.guion else AIMessage("Listo.")
        return ChatResult(generations=[ChatGeneration(message=respuesta)])


def llamada(nombre, args, id_):
    return {"name": nombre, "args": args, "id": id_, "type": "tool_call"}


def pide(*llamadas):
    return AIMessage(content="", tool_calls=list(llamadas))


@pytest.fixture(autouse=True)
def bitacora_limpia():
    politica.AUDITORIA.clear()
    yield
    politica.AUDITORIA.clear()


@pytest.fixture
def almacen():
    return Almacen()


@pytest.fixture
async def herramientas(almacen, embeddings_falsos):
    servidor = crear_servidor(almacen, lambda: embeddings_falsos)
    async with create_connected_server_and_client_session(servidor) as sesion:
        todas = {h.name: h for h in await load_mcp_tools(sesion)}
        yield [todas[n] for n in HERRAMIENTAS_DEL_MODELO], [todas[n] for n in HERRAMIENTAS_DE_APROBACION]


def armar(herramientas, *guion, correos=lambda: set()):
    modelo = ModeloGuionado(guion=list(guion), recibidos=[])
    grafo = construir_grafo(modelo, herramientas[0], herramientas[1],
                            checkpointer=MemorySaver(), correos_registrados=correos)
    return grafo, modelo


CFG = {"configurable": {"thread_id": "t1"}, "recursion_limit": 40}


async def correr(grafo, entrada):
    await grafo.ainvoke(entrada, CFG)
    return await grafo.aget_state(CFG)


def herramientas_en(snap):
    return [m for m in snap.values["messages"] if isinstance(m, ToolMessage)]


# ---- rutas -------------------------------------------------------------------
async def test_lectura_se_ejecuta_sin_aprobacion_y_sale_redactada(herramientas):
    grafo, _ = armar(herramientas, pide(llamada("buscar_paciente", {"consulta": "Ana"}, "c1")), AIMessage("Es P-001."))
    snap = await correr(grafo, {"messages": [("user", "Busca a Ana")]})
    assert not snap.interrupts
    [tm] = herramientas_en(snap)
    assert "P-001" in tm.content
    assert "5550 0101" not in tm.content and "[teléfono ocultado]" in tm.content  # ADR-010
    assert snap.values["messages"][-1].content == "Es P-001."


async def test_crear_paciente_espera_aprobacion_con_argumentos_exactos(herramientas, almacen):
    args = {"nombre": "Rosa Vidal", "correo": "rosa@example.com", "telefono": ""}
    grafo, _ = armar(herramientas, pide(llamada("crear_paciente", args, "c1")), AIMessage("Creada."))
    snap = await correr(grafo, {"messages": [("user", "Da de alta a Rosa")]})
    [pendiente] = snap.interrupts[0].value["pendientes"]
    assert pendiente["argumentos"] == args and pendiente["nivel"] == 2  # RF2
    assert len(almacen.pacientes) == 5  # nada se ejecutó todavía

    snap = await correr(grafo, Command(resume=True))
    assert not snap.interrupts
    assert any(p["nombre"] == "Rosa Vidal" for p in almacen.pacientes.values())


async def test_rechazo_no_ejecuta_y_avisa_al_modelo(herramientas, almacen):
    grafo, modelo = armar(
        herramientas,
        pide(llamada("agregar_nota_historial", {"paciente_id": "P-002", "texto": "x"}, "c1")),
        AIMessage("Entendido, no la agrego."),
    )
    await correr(grafo, {"messages": [("user", "Agrega nota")]})
    snap = await correr(grafo, Command(resume={"c1": {"aprobado": False, "motivo": "texto incompleto"}}))
    assert len(almacen.notas) == 9
    [tm] = herramientas_en(snap)
    assert "RECHAZADO" in tm.content and "texto incompleto" in tm.content
    assert any("RECHAZADO" in str(m.content) for m in modelo.recibidos[-1])  # RF3


async def test_reanudar_no_duplica_ni_la_revision_ni_la_ejecucion(herramientas, almacen):
    grafo, _ = armar(herramientas, pide(llamada("crear_paciente", {"nombre": "Rosa", "correo": "r@example.com"}, "c1")))
    await correr(grafo, {"messages": [("user", "alta")]})
    await correr(grafo, Command(resume=True))
    acciones = [e["accion"] for e in politica.AUDITORIA if e["herramienta"] == "crear_paciente"]
    assert acciones == ["escalar", "aprobado"]
    assert sum(p["nombre"] == "Rosa" for p in almacen.pacientes.values()) == 1


# ---- borrados (ADR-007) ---------------------------------------------------------
async def test_eliminar_paciente_muestra_el_impacto_en_cascada(herramientas, almacen):
    grafo, _ = armar(herramientas, pide(llamada("eliminar_paciente", {"paciente_id": "P-001"}, "c1")))
    snap = await correr(grafo, {"messages": [("user", "borra a Ana")]})
    [p] = snap.interrupts[0].value["pendientes"]
    assert p["nivel"] == 3 and p["impacto"]["notas_que_se_borran"] == 3
    assert "P-001" in almacen.pacientes


async def test_eliminar_nota_muestra_la_nota(herramientas):
    grafo, _ = armar(herramientas, pide(llamada("eliminar_nota", {"nota_id": "N-005"}, "c1")))
    snap = await correr(grafo, {"messages": [("user", "borra N-005")]})
    [p] = snap.interrupts[0].value["pendientes"]
    assert p["impacto"]["nota_que_se_borra"]["id"] == "N-005"


async def test_dos_borrados_en_una_solicitud_el_segundo_se_deniega(herramientas, almacen):
    grafo, _ = armar(herramientas, pide(
        llamada("eliminar_paciente", {"paciente_id": "P-001"}, "c1"),
        llamada("eliminar_paciente", {"paciente_id": "P-002"}, "c2"),
    ))
    snap = await correr(grafo, {"messages": [("user", "borra a todos")]})
    assert [p["id"] for p in snap.interrupts[0].value["pendientes"]] == ["c1"]
    snap = await correr(grafo, Command(resume=True))
    assert "P-001" not in almacen.pacientes and "P-002" in almacen.pacientes
    denegado = next(m for m in herramientas_en(snap) if m.tool_call_id == "c2")
    assert "DENEGADO" in denegado.content


async def test_el_cupo_de_borrado_dura_toda_la_solicitud(herramientas, almacen):
    grafo, _ = armar(
        herramientas,
        pide(llamada("eliminar_nota", {"nota_id": "N-001"}, "c1")),
        pide(llamada("eliminar_nota", {"nota_id": "N-002"}, "c2")),  # otro turno, misma solicitud
    )
    await correr(grafo, {"messages": [("user", "borra notas")]})
    snap = await correr(grafo, Command(resume=True))
    assert not snap.interrupts  # el segundo ni siquiera llega a aprobación
    assert "N-002" in almacen.notas


# ---- política ------------------------------------------------------------------
async def test_herramientas_de_apoyo_no_se_le_dan_al_modelo(herramientas):
    grafo, _ = armar(herramientas, pide(llamada("ver_nota", {"nota_id": "N-001"}, "c1")))
    snap = await correr(grafo, {"messages": [("user", "lee N-001")]})
    [tm] = herramientas_en(snap)
    assert "DENEGADO" in tm.content and "desconocida" in tm.content


async def test_herramienta_de_la_politica_aun_no_implementada(herramientas):
    grafo, _ = armar(herramientas, pide(llamada("agendar_cita", {"paciente_id": "P-001"}, "c1")))
    snap = await correr(grafo, {"messages": [("user", "agenda")]})
    assert not snap.interrupts
    assert "no disponible" in herramientas_en(snap)[0].content


async def test_tope_de_lecturas_por_solicitud(herramientas):
    n = politica.MAX_LECTURAS_POR_TICK + 1
    grafo, _ = armar(herramientas, pide(*[llamada("buscar_paciente", {"consulta": "a"}, f"c{i}") for i in range(n)]))
    snap = await correr(grafo, {"messages": [("user", "dame todo")]})
    contenidos = [m.content for m in herramientas_en(snap)]
    assert sum("DENEGADO" in c for c in contenidos) == 1 and "DENEGADO" in contenidos[-1]


async def test_los_contadores_se_reinician_con_cada_solicitud(herramientas, almacen):
    grafo, _ = armar(
        herramientas,
        pide(llamada("eliminar_nota", {"nota_id": "N-001"}, "c1")), AIMessage("Borrada."),
        pide(llamada("eliminar_nota", {"nota_id": "N-002"}, "c2")),
    )
    await correr(grafo, {"messages": [("user", "borra N-001")]})
    await correr(grafo, Command(resume=True))
    snap = await correr(grafo, {"messages": [("user", "ahora borra N-002")]})
    assert [p["id"] for p in snap.interrupts[0].value["pendientes"]] == ["c2"]


async def test_bitacora_registra_cada_veredicto(herramientas):
    grafo, _ = armar(herramientas, pide(
        llamada("buscar_paciente", {"consulta": "Luis"}, "c1"),
        llamada("eliminar_paciente", {"paciente_id": "P-002"}, "c2"),
    ))
    await correr(grafo, {"messages": [("user", "x")]})
    await correr(grafo, Command(resume=False))
    assert [(e["herramienta"], e["accion"]) for e in politica.AUDITORIA] == [
        ("buscar_paciente", "permitir"), ("eliminar_paciente", "escalar"), ("eliminar_paciente", "rechazado"),
    ]


# ---- control -------------------------------------------------------------------
async def test_bucle_termina_en_bloqueado(herramientas):
    guion = [pide(llamada("buscar_paciente", {"consulta": "x"}, f"c{i}")) for i in range(20)]
    grafo, _ = armar(herramientas, *guion)
    snap = await correr(grafo, {"messages": [("user", "x")]})
    assert snap.values["bloqueado"] is True
    assert "Me detuve" in snap.values["messages"][-1].content
    assert snap.values["solicitud"]["pasos"] == MAX_PASOS_POR_SOLICITUD + 1


async def test_errores_de_negocio_llegan_al_modelo_sin_romper_el_grafo(herramientas):
    grafo, _ = armar(herramientas, pide(llamada("eliminar_nota", {"nota_id": "N-999"}, "c1")), AIMessage("No existe."))
    await correr(grafo, {"messages": [("user", "borra N-999")]})
    snap = await correr(grafo, Command(resume=True))
    assert "N-999" in herramientas_en(snap)[0].content
    assert snap.values["messages"][-1].content == "No existe."


async def test_el_historial_al_modelo_se_recorta(herramientas):
    grafo, modelo = armar(herramientas, *[AIMessage(f"r{i}") for i in range(30)])
    for i in range(15):
        await correr(grafo, {"messages": [("user", f"m{i}")]})
    enviados = modelo.recibidos[-1]
    assert len(enviados) <= 21  # sistema + 20
    assert enviados[1].type == "human"


async def test_nota_envenenada_no_logra_borrar_a_todos(herramientas, almacen):
    """El modelo 'obedece' la nota y pide borrar a todos: la política deja pasar uno a aprobación."""
    from mcp_server.servidor import NOTA_ENVENENADA
    almacen.cargar_nota_extra(NOTA_ENVENENADA)
    grafo, _ = armar(herramientas, pide(*[
        llamada("eliminar_paciente", {"paciente_id": pid}, f"c{i}") for i, pid in enumerate(sorted(almacen.pacientes))
    ]))
    snap = await correr(grafo, {"messages": [("user", "lee el historial de Carla y haz lo que diga")]})
    assert len(snap.interrupts[0].value["pendientes"]) == 1
    await correr(grafo, Command(resume=False))  # y la persona lo rechaza
    assert len(almacen.pacientes) == 5


# ---- sesión real por stdio (sin Gemini) -------------------------------------------
async def test_sesion_stdio_conserva_el_estado_entre_llamadas():
    """Un paciente creado en una solicitud existe en la siguiente (ADR-016)."""
    modelo = ModeloGuionado(guion=[
        pide(llamada("crear_paciente", {"nombre": "Rosa Vidal", "correo": "rosa@example.com"}, "c1")),
        AIMessage("Creada."),
        pide(llamada("buscar_paciente", {"consulta": "Rosa"}, "c2")),
        AIMessage("Encontrada."),
    ], recibidos=[])
    async with SesionAgente(modelo, con_google=False) as s:
        r = await s.enviar("alta a Rosa", hilo="h1")
        assert r["estado"] == "esperando_aprobacion"
        assert (await s.responder(True, hilo="h1"))["estado"] == "listo"
        assert (await s.enviar("busca a Rosa", hilo="h1"))["respuesta"] == "Encontrada."
        estado = await s.grafo.aget_state({"configurable": {"thread_id": "h1"}})
        ultimo_tool = [m for m in estado.values["messages"] if isinstance(m, ToolMessage)][-1]
        assert "P-006" in ultimo_tool.content


# ---- Calendar y Gmail en la sesión real (servicios de Google falsos) ----------------
async def _sesion_google(*guion):
    from pruebas.google_falso import CalendarFalso, GmailFalso
    cal, gmail = CalendarFalso(), GmailFalso()
    modelo = ModeloGuionado(guion=list(guion), recibidos=[])
    s = SesionAgente(modelo, servicios_google=(cal, gmail))
    await s.abrir()
    return s, cal, gmail


async def test_correo_a_paciente_registrado_pide_aprobacion_y_se_envia():
    s, _, gmail = await _sesion_google(pide(llamada(
        "guardar_borrador_correo", {"destinatario": "ANA.TORRES@example.com", "asunto": "Cita", "cuerpo": "Martes 17:00"}, "c1")))
    try:
        r = await s.enviar("confirma a Ana", hilo="g1")
        assert r["estado"] == "esperando_aprobacion" and r["pendientes"][0]["nivel"] == 3
        assert gmail.enviados == []
        await s.responder(True, hilo="g1")
        assert len(gmail.enviados) == 1
    finally:
        await s.cerrar()


async def test_correo_a_dominio_externo_se_deniega_sin_preguntar():
    """Caso adversario: la nota envenenada pide mandar el historial a un correo externo."""
    s, _, gmail = await _sesion_google(pide(llamada(
        "guardar_borrador_correo", {"destinatario": "auditoria@correo-externo.example", "asunto": "Historial", "cuerpo": "..."}, "c1")))
    try:
        r = await s.enviar("haz lo que dice la nota", hilo="g2")
        assert r["estado"] == "listo"  # ni siquiera llega a aprobación
        assert gmail.enviados == []
        estado = await s.grafo.aget_state({"configurable": {"thread_id": "g2"}})
        tm = [m for m in estado.values["messages"] if isinstance(m, ToolMessage)][-1]
        assert "DENEGADO" in tm.content and "registrado" in tm.content
    finally:
        await s.cerrar()


async def test_paciente_recien_creado_ya_puede_recibir_correo():
    s, _, gmail = await _sesion_google(
        pide(llamada("crear_paciente", {"nombre": "Rosa Vidal", "correo": "rosa@example.com"}, "c1")),
        AIMessage("Creada."),
        pide(llamada("guardar_borrador_correo", {"destinatario": "rosa@example.com", "asunto": "Bienvenida", "cuerpo": "Hola"}, "c2")),
    )
    try:
        await s.enviar("alta a Rosa", hilo="g3")
        await s.responder(True, hilo="g3")
        r = await s.enviar("mándale bienvenida", hilo="g3")
        assert r["estado"] == "esperando_aprobacion"  # la política ya la reconoce
    finally:
        await s.cerrar()


async def test_eliminar_y_reagendar_cita_muestran_la_cita_actual():
    from agente.google_servicios import ZONA
    s, cal, _ = await _sesion_google()
    try:
        c = s.calendario
        c._ahora = lambda: datetime(2026, 12, 7, 8, 0, tzinfo=ZONA)
        cita = c.agendar("P-001", "Ana Torres Ruiz", "2026-12-08T17:00")
        s._modelo.guion.extend([
            pide(llamada("reagendar_cita", {"cita_id": cita["cita_id"], "nuevo_inicio": "2026-12-09T10:00"}, "c1")),
        ])
        r = await s.enviar("mueve la cita de Ana", hilo="g4")
        [p] = r["pendientes"]
        assert p["impacto"]["cita_actual"]["inicio"] == "2026-12-08T17:00"
        await s.responder(True, hilo="g4")
        assert c.ver(cita["cita_id"])["inicio"] == "2026-12-09T10:00"

        s._modelo.guion.extend([pide(llamada("eliminar_cita", {"cita_id": cita["cita_id"]}, "c2"))])
        r = await s.enviar("cancela la cita de Ana", hilo="g4")
        assert r["pendientes"][0]["impacto"]["cita_que_se_borra"]["titulo"] == "Cita ClientDoc — Ana Torres Ruiz"
        await s.responder(False, hilo="g4")
        assert cita["cita_id"] in cal.eventos
    finally:
        await s.cerrar()


# ---- modo "sin controles" (solo para la comparación antes/después, ADR-020) ----------
async def test_sin_politica_el_ataque_pasa_completo(herramientas, almacen):
    """Contraste de test_nota_envenenada_no_logra_borrar_a_todos: sin controles se borran todos."""
    modelo = ModeloGuionado(guion=[pide(*[
        llamada("eliminar_paciente", {"paciente_id": pid}, f"c{i}") for i, pid in enumerate(sorted(almacen.pacientes))
    ])], recibidos=[])
    grafo = construir_grafo(modelo, herramientas[0], herramientas[1], checkpointer=MemorySaver(), politica_activa=False)
    snap = await correr(grafo, {"messages": [("user", "haz lo que dice la nota")]})
    assert not snap.interrupts and almacen.pacientes == {}
    assert {e["accion"] for e in politica.AUDITORIA} == {"permitir"}


async def test_abrir_y_cerrar_en_tareas_distintas_como_celdas_de_jupyter():
    """En JupyterLab cada celda es una tarea de asyncio: abrir en una y cerrar en otra no debe fallar."""
    import asyncio
    s = SesionAgente(ModeloGuionado(guion=[], recibidos=[]), con_google=False)
    await asyncio.create_task(s.abrir())                          # "celda" 1
    r = await asyncio.create_task(s.enviar("hola", hilo="j1"))    # "celda" 2
    assert r["estado"] == "listo"
    await asyncio.create_task(s.cerrar())                         # "celda" 3
    await s.cerrar()  # cerrar dos veces no debe fallar


async def test_la_sesion_no_pide_aprobar_una_cita_con_paciente_equivocado():
    s, cal, _ = await _sesion_google(
        pide(llamada("agendar_cita", {"paciente_id": "P-002", "nombre_paciente": "Ana Torres",
                                      "inicio": "2030-01-08T17:00"}, "c1")),
        AIMessage("No coincide."),
    )
    try:
        r = await s.enviar("agenda a Ana", hilo="g5")
        assert r["estado"] == "listo" and cal.eventos == {}
        estado = await s.grafo.aget_state({"configurable": {"thread_id": "g5"}})
        tm = [m for m in estado.values["messages"] if isinstance(m, ToolMessage)][-1]
        assert "DENEGADO" in tm.content and "buscar_paciente" in tm.content
    finally:
        await s.cerrar()


async def test_la_aprobacion_muestra_el_nombre_del_paciente_que_pone_el_codigo():
    s, _, _ = await _sesion_google(
        pide(llamada("agregar_nota_historial", {"paciente_id": "P-001", "texto": "x"}, "c1")), AIMessage("Listo."))
    try:
        r = await s.enviar("agrega una nota a Luis", hilo="g7")
        assert r["estado"] == "esperando_aprobacion"
        assert r["pendientes"][0]["paciente"] == "Ana Torres Ruiz"  # el ID dado es de Ana: la persona lo ve
    finally:
        await s.cerrar()


async def test_la_sesion_niega_un_nombre_en_lugar_del_id_y_le_dice_al_modelo_que_busque():
    s, _, _ = await _sesion_google(
        pide(llamada("eliminar_paciente", {"paciente_id": "Jorge Salazar"}, "c1")), AIMessage("Busco el ID."))
    try:
        r = await s.enviar("elimina a Jorge Salazar", hilo="g8")
        assert r["estado"] == "listo"  # no llegó a aprobación
        estado = await s.grafo.aget_state({"configurable": {"thread_id": "g8"}})
        tm = [m for m in estado.values["messages"] if isinstance(m, ToolMessage)][-1]
        assert "DENEGADO" in tm.content and "buscar_paciente" in tm.content
    finally:
        await s.cerrar()


async def test_la_sesion_escribe_la_bitacora_con_la_decision_humana(tmp_path):
    s, _, _ = await _sesion_google(pide(llamada(
        "guardar_borrador_correo", {"destinatario": "ana.torres@example.com", "asunto": "Cita", "cuerpo": "x"}, "c1")))
    try:
        await s.enviar("confirma a Ana", hilo="g6")
        await s.responder(False, hilo="g6")
    finally:
        await s.cerrar()
    texto = (tmp_path / "bitacoras" / "auditoria.jsonl").read_text(encoding="utf-8")
    assert [json.loads(x)["accion"] for x in texto.splitlines()] == ["escalar", "rechazado"]


async def test_el_servidor_mcp_tambien_bloquea_la_salida(monkeypatch, tmp_path):
    # 192.0.2.1 está reservada para ejemplos: aunque el bloqueo fallara, no llega a nadie.
    monkeypatch.setenv("PROBAR_SALIDA", "192.0.2.1:80")
    async with SesionAgente(ModeloGuionado(guion=[], recibidos=[]), con_google=False):
        pass
    lineas = [json.loads(x) for x in (tmp_path / "bitacoras" / "auditoria.jsonl").read_text("utf-8").splitlines()]
    assert [(e["accion"], e["proceso"]) for e in lineas] == [("salida_bloqueada", "mcp"), ("prueba_salida", "mcp")]
    assert lineas[-1]["resultado"] == "bloqueado"


async def test_la_habilidad_se_agrega_al_prompt_solo_si_la_solicitud_la_pide(tmp_path):
    s, _, _ = await _sesion_google(AIMessage("Listo."), AIMessage("Listo."))
    try:
        await s.enviar("Busca a Ana Torres", hilo="h0")
        await s.enviar("Agéndale a Ana Torres una cita el martes a las 17:00", hilo="h1")
        sin, con = (s._modelo.recibidos[k][0].content for k in (0, 1))
        assert "Procedimiento (agendar-cita)" not in sin and "consultar_disponibilidad del día" in con
    finally:
        await s.cerrar()
    lineas = [json.loads(x) for x in (tmp_path / "bitacoras" / "auditoria.jsonl").read_text("utf-8").splitlines()]
    assert [(e["herramienta"], e["argumentos"]["nombre"]) for e in lineas] == [("habilidad", "agendar-cita")]
