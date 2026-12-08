"""Calendario en SQLite y borradores .eml (ADR-018). Todo en carpetas temporales."""
import email
import email.policy
from datetime import datetime

import pytest

from agente.borradores import BorradoresLocales
from agente.calendario_local import CalendarioLocal
from agente.google_servicios import ZONA, Calendario, Correo, ErrorCalendario


def _calendario(ruta):
    return Calendario(CalendarioLocal(ruta), ahora=lambda: datetime(2026, 12, 7, 8, 0, tzinfo=ZONA))


def test_la_cita_sigue_al_reabrir_y_ocupa_el_horario(tmp_path):
    ruta = tmp_path / "agenda.sqlite"
    cita = _calendario(ruta).agendar("P-001", "Ana Torres Ruiz", "2026-12-08T17:00")
    otro = _calendario(ruta)  # como si se reiniciara el agente
    assert otro.ver(cita["cita_id"])["inicio"] == "2026-12-08T17:00"
    assert "2026-12-08T17:00" not in otro.disponibilidad("2026-12-08")["huecos_libres"]
    with pytest.raises(ErrorCalendario, match="ocupado"):
        otro.agendar("P-002", "Luis Mendoza Vega", "2026-12-08T17:00")


def test_reagendar_y_eliminar(tmp_path):
    cal = _calendario(tmp_path / "agenda.sqlite")
    cita = cal.agendar("P-001", "Ana Torres Ruiz", "2026-12-08T17:00")
    assert cal.reagendar(cita["cita_id"], "2026-12-09T10:00")["despues"]["cita_id"] == cita["cita_id"]
    cal.eliminar(cita["cita_id"])
    with pytest.raises(ErrorCalendario, match="No existe"):
        cal.ver(cita["cita_id"])


def test_el_correo_queda_como_borrador_eml(tmp_path):
    carpeta = tmp_path / "borradores"
    r = Correo(BorradoresLocales(carpeta)).guardar("ana.torres@example.com", "Confirmación", "Martes 17:00.")
    [archivo] = carpeta.glob("*.eml")
    mensaje = email.message_from_bytes(archivo.read_bytes(), policy=email.policy.default)
    assert r["guardado"] and r["borrador"] == archivo.name
    assert mensaje["To"] == "ana.torres@example.com" and "17:00" in mensaje.get_content()
