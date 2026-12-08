"""Borradores de correo como archivos .eml. Nada se envía (ADR-018).

Imita la forma de llamada de Gmail: `servicio.users().messages().send(...).execute()`.
"""
from __future__ import annotations

import base64
import uuid
from datetime import datetime
from pathlib import Path


class _Llamada:
    def __init__(self, fn):
        self.execute = fn


class BorradoresLocales:
    def __init__(self, carpeta: Path | str):
        self.carpeta = Path(carpeta)

    def users(self) -> "BorradoresLocales":
        return self

    def messages(self) -> "BorradoresLocales":
        return self

    def send(self, userId, body):
        def f():
            self.carpeta.mkdir(parents=True, exist_ok=True)
            nombre = f"borrador-{datetime.now():%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:4]}.eml"
            (self.carpeta / nombre).write_bytes(base64.urlsafe_b64decode(body["raw"]))
            return {"id": nombre}
        return _Llamada(f)
