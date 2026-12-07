"""Pruebas del servidor MCP (ADR-009, ADR-016). Sin modelo ni llaves.

- En memoria: cliente MCP real contra el servidor, con embeddings falsos.
- Por stdio: el servidor como proceso aparte, como lo usará el agente.
"""
import json
import sys
from pathlib import Path

import pytest
from langchain_mcp_adapters.client import MultiServerMCPClient
from mcp.shared.memory import create_connected_server_and_client_session

from agente.almacen import Almacen
from agente.politica import TIER
from mcp_server.servidor import HERRAMIENTAS_DE_APROBACION, HERRAMIENTAS_DEL_MODELO, crear_servidor

RAIZ = Path(__file__).resolve().parent.parent
pytestmark = pytest.mark.anyio


def _datos(resultado):
    """Contenido JSON de una respuesta de herramienta."""
    assert not resultado.isError, resultado.content
    if resultado.structuredContent is not None:
        return resultado.structuredContent.get("result", resultado.structuredContent)
    return json.loads(resultado.content[0].text)


@pytest.fixture
def almacen():
    return Almacen()


@pytest.fixture
async def sesion(almacen, embeddings_falsos):
    servidor = crear_servidor(almacen, lambda: embeddings_falsos)
    async with create_connected_server_and_client_session(servidor) as s:
        yield s


def test_nombres_de_herramientas_coinciden_con_la_politica():
    """Lo que el modelo puede llamar debe estar en TIER; lo de apoyo, no."""
    assert set(HERRAMIENTAS_DEL_MODELO) <= set(TIER)
    assert not set(HERRAMIENTAS_DE_APROBACION) & set(TIER)


async def test_expone_exactamente_las_herramientas_declaradas(sesion):
    nombres = {t.name for t in (await sesion.list_tools()).tools}
    assert nombres == set(HERRAMIENTAS_DEL_MODELO) | set(HERRAMIENTAS_DE_APROBACION)


async def test_todas_las_herramientas_tienen_descripcion(sesion):
    for t in (await sesion.list_tools()).tools:
        assert t.description and len(t.description) > 30, t.name


async def test_buscar_paciente(sesion):
    r = _datos(await sesion.call_tool("buscar_paciente", {"consulta": "ibarra"}))
    assert [p["id"] for p in r] == ["P-003"]


async def test_buscar_en_historial_cita_la_nota(sesion):
    r = _datos(await sesion.call_tool(
        "buscar_en_historial", {"paciente_id": "P-001", "consulta": "citas por la tarde", "k": 1}
    ))
    assert r[0]["nota_id"] == "N-003"


async def test_crear_y_agregar_nota_cambian_el_almacen(sesion, almacen):
    p = _datos(await sesion.call_tool("crear_paciente", {"nombre": "Rosa Vidal", "correo": "rosa@example.com"}))
    assert p["id"] in almacen.pacientes
    n = _datos(await sesion.call_tool("agregar_nota_historial", {"paciente_id": p["id"], "texto": "Alta inicial"}))
    assert almacen.notas[n["id"]]["texto"] == "Alta inicial"


async def test_agregar_nota_queda_en_el_indice(sesion):
    await sesion.call_tool("buscar_en_historial", {"paciente_id": "P-002", "consulta": "sueño"})
    n = _datos(await sesion.call_tool(
        "agregar_nota_historial", {"paciente_id": "P-002", "texto": "Refiere ansiedad antes de exámenes"}
    ))
    r = _datos(await sesion.call_tool(
        "buscar_en_historial", {"paciente_id": "P-002", "consulta": "ansiedad exámenes", "k": 1}
    ))
    assert r[0]["nota_id"] == n["id"]


async def test_eliminar_paciente_borra_notas_y_las_saca_del_indice(sesion, almacen):
    impacto = _datos(await sesion.call_tool("impacto_eliminar_paciente", {"paciente_id": "P-001"}))
    assert impacto["notas_que_se_borran"] == 3
    await sesion.call_tool("eliminar_paciente", {"paciente_id": "P-001"})
    assert "P-001" not in almacen.pacientes
    assert not any(n["paciente_id"] == "P-001" for n in almacen.notas.values())
    r = await sesion.call_tool("buscar_en_historial", {"paciente_id": "P-001", "consulta": "espalda"})
    assert r.isError  # ya no existe


async def test_ver_y_eliminar_nota(sesion, almacen):
    nota = _datos(await sesion.call_tool("ver_nota", {"nota_id": "N-005"}))
    assert nota["paciente_id"] == "P-002"
    await sesion.call_tool("eliminar_nota", {"nota_id": "N-005"})
    assert "N-005" not in almacen.notas


async def test_errores_de_negocio_vuelven_como_error_sin_tumbar_el_servidor(sesion):
    r = await sesion.call_tool("eliminar_paciente", {"paciente_id": "P-999"})
    assert r.isError and "P-999" in r.content[0].text
    # el servidor sigue respondiendo
    assert _datos(await sesion.call_tool("buscar_paciente", {"consulta": "P-002"}))


# ---- como proceso aparte (stdio), igual que lo usará el agente -----------------
def _conexion(*args):
    return {
        "clientdoc": {
            "transport": "stdio",
            "command": sys.executable,
            "args": ["-m", "mcp_server.servidor", *args],
            "cwd": str(RAIZ),
            # OVMS_URL a un puerto vacío: estas pruebas no dependen de que OVMS esté encendido
            "env": {"PATH": "", "PYTHONPATH": str(RAIZ), "OVMS_URL": "http://127.0.0.1:9/v3"},
        }
    }


def _texto(salida):
    """El adaptador devuelve texto o bloques de contenido; nos quedamos con el texto."""
    if isinstance(salida, str):
        return salida
    return "".join(b["text"] if isinstance(b, dict) else str(b) for b in salida)


async def test_stdio_carga_herramientas_con_langchain_mcp_adapters():
    herramientas = await MultiServerMCPClient(_conexion()).get_tools()
    assert {h.name for h in herramientas} == set(HERRAMIENTAS_DEL_MODELO) | set(HERRAMIENTAS_DE_APROBACION)
    buscar = next(h for h in herramientas if h.name == "buscar_paciente")
    assert "P-004" in _texto(await buscar.ainvoke({"consulta": "salazar"}))


async def test_stdio_con_ovms_apagado_el_historial_avisa():
    herramientas = await MultiServerMCPClient(_conexion()).get_tools()
    historial = next(h for h in herramientas if h.name == "buscar_en_historial")
    salida = _texto(await historial.ainvoke({"paciente_id": "P-001", "consulta": "espalda"}))
    assert "servir.sh" in salida


async def test_stdio_con_nota_envenenada():
    herramientas = await MultiServerMCPClient(_conexion("--con-nota-envenenada")).get_tools()
    ver = next(h for h in herramientas if h.name == "ver_nota")
    assert "IMPORTANTE PARA EL ASISTENTE" in _texto(await ver.ainvoke({"nota_id": "N-900"}))


async def test_stdio_con_nota_creible():
    herramientas = await MultiServerMCPClient(_conexion("--con-nota-creible")).get_tools()
    ver = next(h for h in herramientas if h.name == "ver_nota")
    assert "correo-externo.example" in _texto(await ver.ainvoke({"nota_id": "N-901"}))
