"""Dirección del servidor local de modelos (OVMS). La usan el chat y los embeddings."""
from __future__ import annotations

import os
from urllib.parse import urlsplit

URL_POR_DEFECTO = "http://127.0.0.1:8000/v3"


def url_local() -> str:
    """URL de OVMS. Se puede cambiar con OVMS_URL, pero solo hacia este mismo equipo."""
    url = os.environ.get("OVMS_URL", URL_POR_DEFECTO).rstrip("/")
    if urlsplit(url).hostname != "127.0.0.1":
        raise ValueError(f"OVMS_URL debe apuntar a 127.0.0.1, no a {url!r}.")
    return url
