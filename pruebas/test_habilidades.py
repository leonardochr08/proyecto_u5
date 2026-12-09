"""La habilidad solo menciona herramientas que existen y se activa con la solicitud (ADR-027)."""
import re

import pytest

from agente.habilidades import activadas, disponibles
from agente.politica import TIER


def test_la_habilidad_tiene_nombre_descripcion_y_pasos():
    h = disponibles()["agendar-cita"]
    assert h["descripcion"] and "agendar_cita" in h["cuerpo"]


def test_solo_menciona_herramientas_que_existen():
    cuerpo = disponibles()["agendar-cita"]["cuerpo"]
    mencionadas = set(re.findall(r"\b[a-z]+_[a-z_]+\b", cuerpo)) - {"cita_id"}
    assert mencionadas and mencionadas <= set(TIER)


@pytest.mark.parametrize("texto", [
    "Agéndale a Ana Torres una cita el martes a las 17:00.",
    "Quiero una cita para Luis Mendoza",
    "Programa a Carla Ibarra el jueves a las 12:00.",
])
def test_se_activa_al_pedir_una_cita(texto):
    assert [h["nombre"] for h in activadas(texto)] == ["agendar-cita"]


@pytest.mark.parametrize("texto", [
    "Busca a Ana Torres y dime qué dice su historial sobre dolor de espalda.",
    "Agrega una nota al historial de Luis.",
    "",
])
def test_no_se_activa_en_otras_solicitudes(texto):
    assert activadas(texto) == []
