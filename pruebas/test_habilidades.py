"""La habilidad solo menciona herramientas que existen (ADR-027)."""
import re

from agente.habilidades import disponibles
from agente.politica import TIER, Contexto, decidir


def test_la_habilidad_tiene_nombre_descripcion_y_pasos():
    h = disponibles()["agendar-cita"]
    assert h["descripcion"] and "agendar_cita" in h["cuerpo"]


def test_solo_menciona_herramientas_que_existen():
    cuerpo = disponibles()["agendar-cita"]["cuerpo"]
    mencionadas = set(re.findall(r"\b[a-z]+_[a-z_]+\b", cuerpo)) - {"cita_id"}
    assert mencionadas and mencionadas <= set(TIER)


def test_cargarla_no_gasta_el_tope_de_lecturas():
    assert decidir("cargar_habilidad", {"nombre": "agendar-cita"}, Contexto(lecturas_previas=99)).accion == "permitir"
