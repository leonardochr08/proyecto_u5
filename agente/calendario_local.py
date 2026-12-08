"""Calendario en un archivo SQLite, con la misma forma de llamada que Google Calendar (ADR-018).

`Calendario` (agente/google_servicios.py) conserva las reglas: horario, choques y citas
propias. Esta clase solo guarda y lee: `servicio.events().insert(...).execute()`.
"""
from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import closing
from datetime import datetime
from pathlib import Path


class _Llamada:
    def __init__(self, fn):
        self.execute = fn


class CalendarioLocal:
    def __init__(self, ruta: Path | str):
        self.ruta = Path(ruta)
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        self._sql("CREATE TABLE IF NOT EXISTS eventos (id TEXT PRIMARY KEY, cuerpo TEXT NOT NULL)")

    def _sql(self, consulta: str, valores: tuple = ()) -> list[tuple]:
        # Una conexión por operación: las herramientas pueden correr en hilos distintos.
        with closing(sqlite3.connect(self.ruta)) as conexion, conexion:
            return conexion.execute(consulta, valores).fetchall()

    def _leer(self, evento_id: str) -> dict:
        filas = self._sql("SELECT cuerpo FROM eventos WHERE id = ?", (evento_id,))
        if not filas:
            raise KeyError(evento_id)
        return json.loads(filas[0][0])

    def events(self) -> "CalendarioLocal":
        return self

    def list(self, calendarId, timeMin, timeMax, **_):
        desde, hasta = datetime.fromisoformat(timeMin), datetime.fromisoformat(timeMax)

        def f():
            eventos = [json.loads(c) for (c,) in self._sql("SELECT cuerpo FROM eventos")]
            dentro = [e for e in eventos
                      if datetime.fromisoformat(e["start"]["dateTime"]) < hasta
                      and desde < datetime.fromisoformat(e["end"]["dateTime"])]
            return {"items": sorted(dentro, key=lambda e: datetime.fromisoformat(e["start"]["dateTime"]))}
        return _Llamada(f)

    def get(self, calendarId, eventId):
        return _Llamada(lambda: self._leer(eventId))

    def insert(self, calendarId, body, **_):
        def f():
            e = {**body, "id": f"ev-{uuid.uuid4().hex[:8]}", "status": "confirmed"}
            self._sql("INSERT INTO eventos (id, cuerpo) VALUES (?, ?)", (e["id"], json.dumps(e, ensure_ascii=False)))
            return e
        return _Llamada(f)

    def patch(self, calendarId, eventId, body, **_):
        def f():
            e = {**self._leer(eventId), **body}
            self._sql("UPDATE eventos SET cuerpo = ? WHERE id = ?", (json.dumps(e, ensure_ascii=False), eventId))
            return e
        return _Llamada(f)

    def delete(self, calendarId, eventId, **_):
        def f():
            self._leer(eventId)  # error claro si no existe
            self._sql("DELETE FROM eventos WHERE id = ?", (eventId,))
            return ""
        return _Llamada(f)
