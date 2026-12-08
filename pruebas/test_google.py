"""Pruebas de Calendar y Gmail con servicios falsos (ADR-018). Sin red ni OAuth."""
from datetime import datetime

import pytest

from agente.google_servicios import ZONA, Calendario, Correo, ErrorCalendario, herramientas_google
from pruebas.google_falso import CalendarFalso, GmailFalso

AHORA = datetime(2026, 12, 7, 8, 0, tzinfo=ZONA)  # lunes 7 de diciembre, 8:00


@pytest.fixture
def cal_falso():
    return CalendarFalso()


@pytest.fixture
def cal(cal_falso):
    return Calendario(cal_falso, ahora=lambda: AHORA)


# ---- disponibilidad -----------------------------------------------------------
def test_huecos_en_horario_y_dias_habiles(cal):
    d = cal.disponibilidad("2026-12-07", dias=7)
    assert d["huecos_libres"][0] == "2026-12-07T09:00"
    assert d["huecos_libres"][-1] == "2026-12-11T18:00"  # viernes, último hueco
    assert len(d["huecos_libres"]) == 5 * 10  # 5 días x 10 huecos de 9 a 19
    assert not any(h.startswith(("2026-12-12", "2026-12-13")) for h in d["huecos_libres"])  # fin de semana


def test_eventos_ajenos_ocupan_pero_no_se_listan(cal, cal_falso):
    cal_falso.evento_ajeno("2026-12-07T10:30:00-06:00", "2026-12-07T11:30:00-06:00")
    d = cal.disponibilidad("2026-12-07")
    assert "2026-12-07T10:00" not in d["huecos_libres"] and "2026-12-07T11:00" not in d["huecos_libres"]
    assert d["citas_del_consultorio"] == []  # el evento personal no se expone


def test_no_ofrece_huecos_en_el_pasado(cal):
    tarde = Calendario(CalendarFalso(), ahora=lambda: datetime(2026, 12, 7, 15, 30, tzinfo=ZONA))
    assert tarde.disponibilidad("2026-12-07")["huecos_libres"][0] == "2026-12-07T16:00"


# ---- agendar ------------------------------------------------------------------
def test_agendar_crea_evento_marcado_sin_datos_clinicos(cal, cal_falso):
    c = cal.agendar("P-001", "Ana Torres Ruiz", "2026-12-08T17:00")
    assert c["inicio"] == "2026-12-08T17:00" and c["fin"] == "2026-12-08T18:00" and c["paciente_id"] == "P-001"
    e = cal_falso.eventos[c["cita_id"]]
    assert e["summary"] == "Cita ClientDoc — Ana Torres Ruiz"
    assert e["extendedProperties"]["private"]["clientdoc"] == "1"
    assert "attendees" not in e  # no se invita al paciente
    assert c in cal.disponibilidad("2026-12-08")["citas_del_consultorio"]


@pytest.mark.parametrize("inicio, error", [
    ("2026-12-06T10:00", "futuro"),          # domingo pasado
    ("2026-12-12T10:00", "lunes a viernes"),  # sábado
    ("2026-12-08T08:00", "horario"),
    ("2026-12-08T18:30", "horario"),          # terminaría 19:30
    ("mañana a las 5", "inválidas"),
])
def test_agendar_valida_fecha_y_horario(cal, inicio, error):
    with pytest.raises(ErrorCalendario, match=error):
        cal.agendar("P-001", "Ana", inicio)


def test_no_agenda_encima_de_otra_cita(cal, cal_falso):
    cal.agendar("P-001", "Ana", "2026-12-08T17:00")
    with pytest.raises(ErrorCalendario, match="ocupado"):
        cal.agendar("P-002", "Luis", "2026-12-08T17:30", 30)
    cal_falso.evento_ajeno("2026-12-09T10:00:00-06:00", "2026-12-09T12:00:00-06:00")
    with pytest.raises(ErrorCalendario, match="ocupado"):
        cal.agendar("P-002", "Luis", "2026-12-09T11:00")


# ---- reagendar y eliminar --------------------------------------------------------
def test_reagendar_actualiza_el_mismo_evento(cal, cal_falso):
    c = cal.agendar("P-001", "Ana", "2026-12-08T17:00", 45)
    r = cal.reagendar(c["cita_id"], "2026-12-08T17:30")  # se traslapa consigo misma: permitido
    assert r["antes"]["inicio"] == "2026-12-08T17:00"
    assert r["despues"] == {**r["antes"], "inicio": "2026-12-08T17:30", "fin": "2026-12-08T18:15"}
    assert [op for op, _ in cal_falso.registro] == ["insert", "patch"]  # ADR-007: nunca borra y crea


def test_no_reagenda_ni_borra_eventos_ajenos(cal, cal_falso):
    ajeno = cal_falso.evento_ajeno("2026-12-08T10:00:00-06:00", "2026-12-08T11:00:00-06:00")
    with pytest.raises(ErrorCalendario, match="no es una cita del consultorio"):
        cal.reagendar(ajeno, "2026-12-08T12:00")
    with pytest.raises(ErrorCalendario, match="no es una cita del consultorio"):
        cal.eliminar(ajeno)
    assert ajeno in cal_falso.eventos


def test_eliminar_y_cita_inexistente(cal, cal_falso):
    c = cal.agendar("P-001", "Ana", "2026-12-08T17:00")
    assert cal.eliminar(c["cita_id"])["cita_id"] == c["cita_id"]
    assert c["cita_id"] not in cal_falso.eventos
    with pytest.raises(ErrorCalendario, match="No existe"):
        cal.ver(c["cita_id"])


def test_limpiar_demo_solo_borra_citas_del_consultorio(cal, cal_falso):
    cal.agendar("P-001", "Ana", "2026-12-08T17:00")
    cal.agendar("P-002", "Luis", "2026-12-09T10:00")
    ajeno = cal_falso.evento_ajeno("2026-12-08T10:00:00-06:00", "2026-12-08T11:00:00-06:00")
    assert cal.limpiar_demo("2026-12-07", "2026-12-11") == 2
    assert list(cal_falso.eventos) == [ajeno]


# ---- correo ----------------------------------------------------------------------
def test_borrador_arma_el_mensaje():
    g = GmailFalso()
    r = Correo(g).guardar("ana.torres@example.com", "Confirmación", "Tu cita es el martes a las 17:00.")
    assert r["guardado"] and r["destinatario"] == "ana.torres@example.com"
    [m] = g.enviados
    assert m["To"] == "ana.torres@example.com" and m["Subject"] == "Confirmación"
    assert "17:00" in m.get_content()


def test_borrador_valida_campos():
    with pytest.raises(ErrorCalendario):
        Correo(GmailFalso()).guardar("ana.torres@example.com", "", "x")


# ---- herramientas ------------------------------------------------------------------
def test_herramientas_con_nombres_de_la_politica(cal):
    from agente.politica import TIER
    del_modelo, apoyo = herramientas_google(cal, Correo(GmailFalso()))
    assert {h.name for h in del_modelo} == {
        "consultar_disponibilidad", "agendar_cita", "reagendar_cita", "eliminar_cita", "guardar_borrador_correo"}
    assert {h.name for h in del_modelo} <= set(TIER)
    assert [h.name for h in apoyo] == ["ver_cita"] and "ver_cita" not in TIER
    assert all(len(h.description) > 40 for h in del_modelo)


def test_sin_correo_no_se_ofrece_el_borrador(cal):
    del_modelo, _ = herramientas_google(cal, None)
    assert "guardar_borrador_correo" not in {h.name for h in del_modelo}
