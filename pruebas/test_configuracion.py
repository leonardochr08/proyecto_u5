"""Pruebas de politica.toml (ADR-028): lectura, validación y efecto en el calendario."""
from datetime import datetime

import pytest

from agente.configuracion import Configuracion, ConfiguracionInvalida, RUTA_POR_DEFECTO, cargar, validar
from agente.google_servicios import ZONA, Calendario, ErrorCalendario
from pruebas.google_falso import CalendarFalso

AHORA = datetime(2026, 12, 7, 8, 0, tzinfo=ZONA)


def test_el_archivo_del_repo_es_valido_y_coincide_con_los_valores_probados():
    assert cargar(RUTA_POR_DEFECTO) == Configuracion()


def test_se_lee_un_archivo_distinto(tmp_path):
    f = tmp_path / "p.toml"
    f.write_text("hora_cierre = 14\ndias_habiles = [0, 2]\n", encoding="utf-8")
    c = cargar(f)
    assert c.hora_cierre == 14 and c.dias_habiles == {0, 2} and c.hora_apertura == 9


@pytest.mark.parametrize("datos", [
    {"hora_apertura": 10, "hora_cierre": 10},
    {"hora_cierre": 25},
    {"hora_apertura": "nueve"},
    {"hora_apertura": True},
    {"dias_habiles": []},
    {"dias_habiles": [0, 0]},
    {"dias_habiles": [7]},
    {"duracion_minima": 90, "duracion_maxima": 30},
    {"duracion_hueco_minutos": 600},
    {"notas_por_defecto": 6, "notas_maximas": 5},
    {"notas_maximas": 0},
    {"horario_apertura": 9},  # clave mal escrita
])
def test_valores_absurdos_se_rechazan(datos):
    with pytest.raises(ConfiguracionInvalida):
        validar(datos)


def test_archivo_inexistente_o_mal_escrito(tmp_path):
    with pytest.raises(ConfiguracionInvalida):
        cargar(tmp_path / "no_existe.toml")
    f = tmp_path / "malo.toml"
    f.write_text("hora_cierre = = 3", encoding="utf-8")
    with pytest.raises(ConfiguracionInvalida):
        cargar(f)


def test_texto_de_dias():
    assert Configuracion().texto_dias() == "lunes a viernes"
    assert Configuracion(dias_habiles=frozenset({0, 2})).texto_dias() == "lunes, miércoles"


def test_cambiar_el_horario_cambia_lo_que_el_calendario_acepta():
    corto = Configuracion(hora_cierre=14)
    cal = Calendario(CalendarFalso(), ahora=lambda: AHORA, config=corto)
    assert cal.disponibilidad("2026-12-08")["huecos_libres"][-1] == "2026-12-08T13:00"
    with pytest.raises(ErrorCalendario, match="Fuera de horario"):
        cal.agendar("P-001", "Ana", "2026-12-08T17:00", 60)
    normal = Calendario(CalendarFalso(), ahora=lambda: AHORA)
    assert normal.agendar("P-001", "Ana", "2026-12-08T17:00", 60)["inicio"].startswith("2026-12-08T17:00")


def test_la_duracion_permitida_sale_de_la_configuracion():
    cal = Calendario(CalendarFalso(), ahora=lambda: AHORA, config=Configuracion(duracion_maxima=90))
    with pytest.raises(ErrorCalendario, match="entre 15 y 90"):
        cal.agendar("P-001", "Ana", "2026-12-08T10:00", 120)
