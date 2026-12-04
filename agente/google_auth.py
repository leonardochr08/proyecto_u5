"""Credenciales OAuth para Google Calendar y Gmail (ADR-008, ADR-013, ADR-018).

Las rutas salen del entorno (.envrc):
    GOOGLE_OAUTH_CREDENTIALS  -> secretos/credentials.json (cliente OAuth "Desktop app")
    GOOGLE_OAUTH_TOKEN        -> secretos/token.json (se crea al autorizar)

La primera vez hay que autorizar en el navegador con la cuenta de PRUEBA:

    python -m agente.google_auth

Después el token se renueva solo.
"""
from __future__ import annotations

import os
from pathlib import Path

# Permisos mínimos: crear/editar/borrar eventos y solo ENVIAR correo (no leer).
SCOPES = [
    "https://www.googleapis.com/auth/calendar.events",
    "https://www.googleapis.com/auth/gmail.send",
]


class ErrorCredenciales(RuntimeError):
    pass


def _ruta(variable: str) -> Path:
    valor = os.environ.get(variable)
    if not valor:
        raise ErrorCredenciales(f"Falta {variable} en el entorno. Revisa tu .envrc y corre `direnv allow` (ADR-013).")
    return Path(valor)


def credenciales(interactivo: bool = False):
    """Devuelve credenciales válidas. Solo abre el navegador si `interactivo=True`."""
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials

    ruta_token = _ruta("GOOGLE_OAUTH_TOKEN")
    cred = None
    if ruta_token.exists():
        cred = Credentials.from_authorized_user_file(str(ruta_token), SCOPES)
        if not set(SCOPES) <= set(cred.scopes or []):
            cred = None  # cambiaron los permisos: hay que volver a autorizar
    if cred and cred.valid:
        return cred
    if cred and cred.expired and cred.refresh_token:
        cred.refresh(Request())
    else:
        if not interactivo:
            raise ErrorCredenciales(
                "No hay token de Google válido. Autoriza una vez con: python -m agente.google_auth"
            )
        from google_auth_oauthlib.flow import InstalledAppFlow

        ruta_cliente = _ruta("GOOGLE_OAUTH_CREDENTIALS")
        if not ruta_cliente.exists():
            raise ErrorCredenciales(
                f"No existe {ruta_cliente}. Descarga el cliente OAuth (Desktop app) de Google Cloud "
                "y guárdalo ahí (ver README)."
            )
        cred = InstalledAppFlow.from_client_secrets_file(str(ruta_cliente), SCOPES).run_local_server(port=0)
    ruta_token.parent.mkdir(parents=True, exist_ok=True)
    ruta_token.write_text(cred.to_json(), encoding="utf-8")
    os.chmod(ruta_token, 0o600)
    return cred


def servicios(interactivo: bool = False):
    """(calendar, gmail) del cliente oficial de Google."""
    from googleapiclient.discovery import build

    cred = credenciales(interactivo)
    return (
        build("calendar", "v3", credentials=cred, cache_discovery=False),
        build("gmail", "v1", credentials=cred, cache_discovery=False),
    )


if __name__ == "__main__":
    credenciales(interactivo=True)
    print("Listo: token guardado en", _ruta("GOOGLE_OAUTH_TOKEN"))
