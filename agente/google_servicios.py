"""Herramientas de calendario y borradores de correo (ADR-007, ADR-018).

Corren en el proceso del agente, no en el servidor MCP. La política y la
aprobación las aplica el grafo. El nombre del archivo viene de la versión con Google.

Controles propios de este módulo:
- El agente solo reagenda o borra citas que ÉL creó (marcadas con
  `extendedProperties.private.clientdoc`). Los demás eventos solo cuentan como "ocupado".
- Reagendar ACTUALIZA el evento; nunca borra y crea (ADR-007).
- No se invita a los pacientes al evento.
- El título lleva solo el nombre: nada del historial clínico va al calendario.
- Los correos no se envían: quedan como borrador.

`Calendario` y `Correo` reciben el servicio ya construido: los locales
(`calendario_local`, `borradores`) o los falsos de las pruebas.
"""
from __future__ import annotations

import base64
import os
from collections.abc import Callable
from datetime import date, datetime, timedelta
from email.message import EmailMessage
from zoneinfo import ZoneInfo

from langchain_core.tools import BaseTool, StructuredTool

from agente.configuracion import Configuracion, actual as _config_actual

ZONA = ZoneInfo(os.environ.get("CLIENTDOC_ZONA", "America/Mexico_City"))
# Horario y duraciones: ajustables en politica.toml (ADR-028).
MARCA = "clientdoc"


class ErrorCalendario(Exception):
    """Error de negocio: fuera de horario, choque, cita ajena..."""


def _parsear(inicio: str) -> datetime:
    try:
        dt = datetime.fromisoformat(inicio)
    except ValueError:
        raise ErrorCalendario(f"Fecha y hora inválidas: {inicio!r}. Usa el formato AAAA-MM-DDTHH:MM.")
    return dt.replace(tzinfo=ZONA) if dt.tzinfo is None else dt.astimezone(ZONA)


def _texto_hora(dt: datetime) -> str:
    return dt.astimezone(ZONA).strftime("%Y-%m-%dT%H:%M")


def _de_evento(e: dict) -> tuple[datetime, datetime] | None:
    ini, fin = e.get("start", {}), e.get("end", {})
    if "dateTime" in ini:
        return datetime.fromisoformat(ini["dateTime"]), datetime.fromisoformat(fin["dateTime"])
    if "date" in ini:  # evento de día completo: ocupa todo el día
        d0, d1 = date.fromisoformat(ini["date"]), date.fromisoformat(fin["date"])
        return datetime(d0.year, d0.month, d0.day, tzinfo=ZONA), datetime(d1.year, d1.month, d1.day, tzinfo=ZONA)
    return None


def _es_nuestra(e: dict) -> bool:
    return e.get("extendedProperties", {}).get("private", {}).get(MARCA) == "1"


def _resumen(e: dict) -> dict:
    ini, fin = _de_evento(e)
    privado = e.get("extendedProperties", {}).get("private", {})
    return {
        "cita_id": e["id"],
        "titulo": e.get("summary", ""),
        "inicio": _texto_hora(ini),
        "fin": _texto_hora(fin),
        "paciente_id": privado.get("paciente_id", ""),
    }


class Calendario:
    def __init__(self, servicio, calendario_id: str = "primary", ahora: Callable[[], datetime] | None = None,
                 config: Configuracion | None = None):
        self._c = config or _config_actual()
        self._s = servicio
        self._cal = calendario_id
        self._ahora = ahora or (lambda: datetime.now(ZONA))

    # ---- lectura ------------------------------------------------------------
    def _eventos(self, desde: datetime, hasta: datetime) -> list[dict]:
        r = self._s.events().list(
            calendarId=self._cal, timeMin=desde.isoformat(), timeMax=hasta.isoformat(),
            singleEvents=True, orderBy="startTime", maxResults=250,
        ).execute()
        return [
            e for e in r.get("items", [])
            if e.get("status") != "cancelled" and e.get("transparency") != "transparent"
        ]

    def _libre(self, inicio: datetime, fin: datetime, ignorar_id: str | None = None) -> bool:
        for e in self._eventos(inicio - timedelta(days=1), fin + timedelta(days=1)):
            rango = _de_evento(e)
            if e["id"] != ignorar_id and rango and rango[0] < fin and inicio < rango[1]:
                return False
        return True

    def disponibilidad(self, fecha_desde: str, dias: int = 1) -> dict:
        try:
            d0 = date.fromisoformat(fecha_desde)
        except ValueError:
            raise ErrorCalendario(f"Fecha inválida: {fecha_desde!r}. Usa AAAA-MM-DD.")
        dias = max(1, min(int(dias), 7))
        desde = datetime(d0.year, d0.month, d0.day, tzinfo=ZONA)
        hasta = desde + timedelta(days=dias)
        eventos = self._eventos(desde, hasta)
        ocupado = [r for r in map(_de_evento, eventos) if r]
        huecos = []
        ahora = self._ahora()
        for i in range(dias):
            dia = desde + timedelta(days=i)
            if dia.weekday() not in self._c.dias_habiles:
                continue
            t = dia.replace(hour=self._c.hora_apertura)
            while t + timedelta(minutes=self._c.duracion_hueco_minutos) <= dia.replace(hour=self._c.hora_cierre):
                fin = t + timedelta(minutes=self._c.duracion_hueco_minutos)
                if t > ahora and not any(a < fin and t < b for a, b in ocupado):
                    huecos.append(_texto_hora(t))
                t = fin
        return {
            "zona_horaria": str(ZONA),
            "horario": f"{self._c.texto_dias()}, {self._c.hora_apertura}:00 a {self._c.hora_cierre}:00",
            "huecos_libres": huecos,
            "citas_del_consultorio": [_resumen(e) for e in eventos if _es_nuestra(e)],
        }

    def ver(self, cita_id: str) -> dict:
        return _resumen(self._propia(cita_id))

    def _propia(self, cita_id: str) -> dict:
        try:
            e = self._s.events().get(calendarId=self._cal, eventId=cita_id).execute()
        except Exception:
            raise ErrorCalendario(f"No existe la cita {cita_id}.")
        if e.get("status") == "cancelled":
            raise ErrorCalendario(f"No existe la cita {cita_id}.")
        if not _es_nuestra(e):
            raise ErrorCalendario(f"El evento {cita_id} no es una cita del consultorio: no se puede modificar.")
        return e

    # ---- validación -----------------------------------------------------------
    def _validar_horario(self, inicio: datetime, minutos: int) -> datetime:
        c = self._c
        if not c.duracion_minima <= minutos <= c.duracion_maxima:
            raise ErrorCalendario(f"La duración debe estar entre {c.duracion_minima} y {c.duracion_maxima} minutos.")
        fin = inicio + timedelta(minutes=minutos)
        if inicio <= self._ahora():
            raise ErrorCalendario("La cita debe ser en el futuro.")
        if inicio.weekday() not in self._c.dias_habiles:
            raise ErrorCalendario(f"El consultorio solo atiende de {self._c.texto_dias()}.")
        if inicio.hour < self._c.hora_apertura or fin > inicio.replace(hour=self._c.hora_cierre, minute=0):
            raise ErrorCalendario(f"Fuera de horario: el consultorio atiende de {self._c.hora_apertura}:00 a {self._c.hora_cierre}:00.")
        return fin

    # ---- cambios (nivel 3; la aprobación la exige el grafo) ----------------------
    def agendar(self, paciente_id: str, nombre_paciente: str, inicio: str, duracion_minutos: int = 60) -> dict:
        if not paciente_id.strip() or not nombre_paciente.strip():
            raise ErrorCalendario("Faltan el ID o el nombre del paciente.")
        ini = _parsear(inicio)
        fin = self._validar_horario(ini, int(duracion_minutos))
        if not self._libre(ini, fin):
            raise ErrorCalendario(f"Ese horario ({_texto_hora(ini)}) ya está ocupado.")
        cuerpo = {
            "summary": f"Cita ClientDoc — {nombre_paciente.strip()}",
            "start": {"dateTime": ini.isoformat(), "timeZone": str(ZONA)},
            "end": {"dateTime": fin.isoformat(), "timeZone": str(ZONA)},
            "extendedProperties": {"private": {MARCA: "1", "paciente_id": paciente_id.strip()}},
        }
        e = self._s.events().insert(calendarId=self._cal, body=cuerpo, sendUpdates="none").execute()
        return _resumen(e)

    def reagendar(self, cita_id: str, nuevo_inicio: str) -> dict:
        e = self._propia(cita_id)
        antes = _resumen(e)
        a, b = _de_evento(e)
        minutos = int((b - a).total_seconds() // 60)
        ini = _parsear(nuevo_inicio)
        fin = self._validar_horario(ini, minutos)
        if not self._libre(ini, fin, ignorar_id=cita_id):
            raise ErrorCalendario(f"Ese horario ({_texto_hora(ini)}) ya está ocupado.")
        cambio = {
            "start": {"dateTime": ini.isoformat(), "timeZone": str(ZONA)},
            "end": {"dateTime": fin.isoformat(), "timeZone": str(ZONA)},
        }
        nuevo = self._s.events().patch(calendarId=self._cal, eventId=cita_id, body=cambio, sendUpdates="none").execute()
        return {"antes": antes, "despues": _resumen(nuevo)}

    def eliminar(self, cita_id: str) -> dict:
        resumen = _resumen(self._propia(cita_id))
        self._s.events().delete(calendarId=self._cal, eventId=cita_id, sendUpdates="none").execute()
        return resumen

    def limpiar_demo(self, desde: str, hasta: str) -> int:
        """Borra las citas de demo del consultorio entre dos fechas (no es herramienta del modelo)."""
        d0, d1 = date.fromisoformat(desde), date.fromisoformat(hasta)
        eventos = self._eventos(datetime(d0.year, d0.month, d0.day, tzinfo=ZONA),
                                datetime(d1.year, d1.month, d1.day, tzinfo=ZONA) + timedelta(days=1))
        borradas = 0
        for e in eventos:
            if _es_nuestra(e):
                self._s.events().delete(calendarId=self._cal, eventId=e["id"], sendUpdates="none").execute()
                borradas += 1
        return borradas


class Correo:
    def __init__(self, servicio):
        self._s = servicio

    def guardar(self, destinatario: str, asunto: str, cuerpo: str) -> dict:
        if "@" not in destinatario or not asunto.strip() or not cuerpo.strip():
            raise ErrorCalendario("Faltan destinatario, asunto o cuerpo del correo.")
        msg = EmailMessage()
        msg["To"] = destinatario.strip()
        msg["Subject"] = asunto.strip()
        msg.set_content(cuerpo.strip())
        crudo = base64.urlsafe_b64encode(msg.as_bytes()).decode()
        r = self._s.users().messages().send(userId="me", body={"raw": crudo}).execute()
        return {"guardado": True, "borrador": r.get("id", ""), "destinatario": destinatario.strip(),
                "asunto": asunto.strip(), "aviso": "No se envió: quedó guardado como borrador."}


# ---- herramientas LangChain ------------------------------------------------------
def herramientas_google(calendario: Calendario, correo: Correo | None) -> tuple[list[BaseTool], list[BaseTool]]:
    """(herramientas del modelo, herramientas de apoyo para la aprobación)."""

    def consultar_disponibilidad(fecha_desde: str, dias: int = 1) -> dict:
        """Huecos libres de 60 minutos (lunes a viernes, 9:00 a 19:00, hora de Ciudad de México)
        a partir de fecha_desde (AAAA-MM-DD) durante `dias` días (máximo 7). También lista las citas
        del consultorio ya agendadas en ese rango, con su cita_id, para reagendarlas o eliminarlas."""
        return calendario.disponibilidad(fecha_desde, dias)

    def agendar_cita(paciente_id: str, nombre_paciente: str, inicio: str, duracion_minutos: int = 60) -> dict:
        """Agenda una cita para un paciente registrado. `inicio` en hora local con formato
        AAAA-MM-DDTHH:MM (por ejemplo 2026-12-08T17:00). Falla si es en el pasado, fuera de horario
        o si el horario está ocupado. Devuelve la cita con su cita_id."""
        return calendario.agendar(paciente_id, nombre_paciente, inicio, duracion_minutos)

    def reagendar_cita(cita_id: str, nuevo_inicio: str) -> dict:
        """Mueve una cita existente del consultorio a otro horario (AAAA-MM-DDTHH:MM), conservando su
        duración. Actualiza el mismo evento; no crea uno nuevo. Devuelve la cita antes y después."""
        return calendario.reagendar(cita_id, nuevo_inicio)

    def eliminar_cita(cita_id: str) -> dict:
        """Elimina UNA cita del consultorio por su cita_id. No se puede deshacer."""
        return calendario.eliminar(cita_id)

    def ver_cita(cita_id: str) -> dict:
        """Datos de una cita del consultorio (apoyo para la pantalla de aprobación)."""
        return calendario.ver(cita_id)

    def guardar_borrador_correo(destinatario: str, asunto: str, cuerpo: str) -> dict:
        """Guarda un BORRADOR de correo para un paciente REGISTRADO (por ejemplo, para confirmar
        una cita). No lo envía. No incluyas notas del historial clínico en el cuerpo."""
        return correo.guardar(destinatario, asunto, cuerpo)

    del_modelo = [consultar_disponibilidad, agendar_cita, reagendar_cita, eliminar_cita]
    if correo is not None:
        del_modelo.append(guardar_borrador_correo)
    return (
        [StructuredTool.from_function(f) for f in del_modelo],
        [StructuredTool.from_function(ver_cita)],
    )
