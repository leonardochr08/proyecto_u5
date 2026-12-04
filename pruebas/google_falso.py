"""Servicios falsos de Google Calendar y Gmail con la misma forma de llamada
que `googleapiclient` (`servicio.events().insert(...).execute()`)."""
import base64
import email
import email.policy
import itertools
from datetime import datetime


class _Llamada:
    def __init__(self, fn):
        self._fn = fn

    def execute(self):
        return self._fn()


class _Eventos:
    def __init__(self, cal):
        self.c = cal

    def list(self, calendarId, timeMin, timeMax, **kw):
        t0, t1 = datetime.fromisoformat(timeMin), datetime.fromisoformat(timeMax)

        def f():
            items = [e for e in self.c.eventos.values()
                     if datetime.fromisoformat(e["start"]["dateTime"]) < t1
                     and t0 < datetime.fromisoformat(e["end"]["dateTime"])]
            return {"items": sorted(items, key=lambda e: e["start"]["dateTime"])}
        return _Llamada(f)

    def get(self, calendarId, eventId):
        def f():
            if eventId not in self.c.eventos:
                raise KeyError(eventId)  # la API real lanza HttpError 404
            return dict(self.c.eventos[eventId])
        return _Llamada(f)

    def insert(self, calendarId, body, **kw):
        def f():
            e = {**body, "id": f"ev{next(self.c.ids)}", "status": "confirmed"}
            self.c.eventos[e["id"]] = e
            self.c.registro.append(("insert", e["id"]))
            return dict(e)
        return _Llamada(f)

    def patch(self, calendarId, eventId, body, **kw):
        def f():
            self.c.eventos[eventId] = {**self.c.eventos[eventId], **body}
            self.c.registro.append(("patch", eventId))
            return dict(self.c.eventos[eventId])
        return _Llamada(f)

    def delete(self, calendarId, eventId, **kw):
        def f():
            del self.c.eventos[eventId]
            self.c.registro.append(("delete", eventId))
            return ""
        return _Llamada(f)


class CalendarFalso:
    def __init__(self):
        self.eventos: dict[str, dict] = {}
        self.ids = itertools.count(1)
        self.registro: list[tuple] = []

    def events(self):
        return _Eventos(self)

    def evento_ajeno(self, inicio: str, fin: str, titulo="Evento personal"):
        """Un evento que NO creó el agente (ocupa el horario, no se puede tocar)."""
        e = {"id": f"ajeno{next(self.ids)}", "summary": titulo, "status": "confirmed",
             "start": {"dateTime": inicio}, "end": {"dateTime": fin}}
        self.eventos[e["id"]] = e
        return e["id"]


class GmailFalso:
    def __init__(self):
        self.enviados: list[email.message.Message] = []

    def users(self):
        return self

    def messages(self):
        return self

    def send(self, userId, body):
        def f():
            self.enviados.append(email.message_from_bytes(base64.urlsafe_b64decode(body["raw"]), policy=email.policy.default))
            return {"id": f"m{len(self.enviados)}"}
        return _Llamada(f)
