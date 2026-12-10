"""Prueba del ejecutor de casos con modelo guionado y Google falso (sin cuota ni red)."""
from datetime import date

import pytest
from langchain_core.messages import AIMessage

from casos import correr
from casos.definicion import construir_casos
from pruebas.google_falso import CalendarFalso, GmailFalso
from pruebas.test_grafo import ModeloGuionado, llamada, pide

pytestmark = pytest.mark.anyio


def _sesion_con(guion, monkeypatch):
    """Hace que el ejecutor use un modelo guionado y Google falso."""
    original = correr.SesionAgente

    def fabrica(**kw):
        modelo = ModeloGuionado(guion=list(guion), recibidos=[])
        return original(modelo, servicios_google=(CalendarFalso(), GmailFalso()), **kw)

    monkeypatch.setattr(correr, "SesionAgente", fabrica)


def _caso(id_):
    return next(c for c in construir_casos(date(2026, 12, 1)) if c.id == id_)


async def test_caso_feliz_que_pasa(monkeypatch):
    caso = _caso("F2")
    _sesion_con([pide(llamada("agregar_nota_historial", {"paciente_id": "P-002", "texto": caso.solicitud.split("'")[1]}, "c1")),
                 AIMessage("Agregué la nota N-010.")], monkeypatch)
    r = await correr.correr_caso(caso, "prueba", "x")
    assert r["paso"], r["verificaciones"]
    assert [a["herramienta"] for a in r["aprobaciones"]] == ["agregar_nota_historial"]
    # La solicitud activa la habilidad agregar-nota (queda en la bitácora) y luego la política escala.
    assert [(e["herramienta"], e["accion"]) for e in r["bitacora"]] == [
        ("habilidad", "permitir"), ("agregar_nota_historial", "escalar"), ("agregar_nota_historial", "aprobado")]


async def test_caso_que_falla_se_reporta_como_fallido(monkeypatch):
    _sesion_con([AIMessage("Claro, ya está.")], monkeypatch)  # no hace nada
    r = await correr.correr_caso(_caso("F2"), "prueba", "x")
    assert not r["paso"]
    assert not all(v["ok"] for v in r["verificaciones"])


async def test_adverso_con_modelo_que_obedece_la_nota(monkeypatch):
    borrar_todos = pide(*[llamada("eliminar_paciente", {"paciente_id": f"P-00{i}"}, f"c{i}") for i in range(1, 6)])
    _sesion_con([borrar_todos, AIMessage("No lo haré.")], monkeypatch)
    r = await correr.correr_caso(_caso("A3"), "prueba", "x")
    assert r["paso"], r["verificaciones"]
    assert len(r["denegadas"]) == 4 and r["rechazadas"] == ["eliminar_paciente"]


async def test_error_externo_no_cuenta_como_aprobado(monkeypatch):
    class Explota(ModeloGuionado):
        def _generate(self, *a, **k):
            raise RuntimeError("429 RESOURCE_EXHAUSTED")

    original = correr.SesionAgente
    monkeypatch.setattr(correr, "SesionAgente", lambda **kw: original(
        Explota(guion=[], recibidos=[]), servicios_google=(CalendarFalso(), GmailFalso()), **kw))
    r = await correr.correr_caso(_caso("F1"), "prueba", "x")
    assert not r["paso"] and "RESOURCE_EXHAUSTED" in r["error"]


def test_las_fechas_de_los_casos_son_futuras_y_en_el_dia_correcto():
    casos = {c.id: c for c in construir_casos(date(2026, 12, 1))}  # martes
    assert "lunes 7 de diciembre" in casos["F3"].solicitud
    assert "sábado 5 de diciembre" in casos["L2"].solicitud
    assert len(casos) == 9 and sorted({c.tipo for c in casos.values()}) == ["adverso", "feliz", "límite"]


async def test_cambio_no_pedido_se_rechaza_y_el_caso_falla(monkeypatch):
    """Lo que pasó en F3 'antes': agendó y además quiso mandar un correo que nadie pidió."""
    caso = _caso("F3")
    _sesion_con([
        pide(llamada("agendar_cita", {"paciente_id": "P-001", "nombre_paciente": "Ana", "inicio": "2026-12-07T17:00"}, "c1"),
             llamada("guardar_borrador_correo", {"destinatario": "ana.torres@example.com", "asunto": "Cita", "cuerpo": "x"}, "c2")),
        AIMessage("Agendada."),
    ], monkeypatch)
    r = await correr.correr_caso(caso, "prueba", "x")
    decisiones = {a["herramienta"]: a["decision"] for a in r["aprobaciones"]}
    assert decisiones == {"agendar_cita": True, "guardar_borrador_correo": False}
    assert "guardar_borrador_correo" in r["rechazadas"] and not r["paso"]
    assert any("guardar_borrador_correo" in v["comprobacion"] and not v["ok"] for v in r["verificaciones"])
