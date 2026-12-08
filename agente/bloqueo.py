"""Bloqueo de conexiones salientes dentro de un proceso de Python (ADR-026).

Python emite un "evento de auditoría" antes de resolver un nombre o abrir una
conexión. `instalar()` registra una función que revisa el destino: si es la
propia máquina, pasa; si no, lanza `SalidaBloqueada` y lo anota en la bitácora.

No es un firewall: no cubre a OVMS, a otros programas ni a código nativo que
abra su propia conexión. Un hook de auditoría no se puede quitar; para apagarlo
(solo para comparar antes y después) se arranca con BLOQUEO_SALIDA=0.
"""
from __future__ import annotations

import ipaddress
import json
import os
import socket
import sys
from datetime import datetime, timezone
from pathlib import Path


class SalidaBloqueada(OSError):
    """Intento de salir de la máquina. Es OSError para que se trate como un fallo de red."""


_estado = {"instalado": False, "proceso": "", "archivo": None}


def activo() -> bool:
    return os.environ.get("BLOQUEO_SALIDA", "1") != "0"


def es_local(host) -> bool:
    if host in (None, "", b""):  # direcciones para escuchar en la propia máquina
        return True
    texto = host.decode() if isinstance(host, bytes) else str(host)
    if texto.lower() == "localhost":
        return True
    try:
        ip = ipaddress.ip_address(texto.split("%")[0])
    except ValueError:
        return False  # cualquier otro nombre habría que preguntarlo afuera
    ip = getattr(ip, "ipv4_mapped", None) or ip
    return ip.is_loopback


def anotar(accion: str, **datos) -> None:
    """Agrega una línea a la bitácora del proceso."""
    archivo = _estado["archivo"]
    if archivo is None:
        return
    entrada = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
               "accion": accion, "proceso": _estado["proceso"], **datos}
    archivo.parent.mkdir(parents=True, exist_ok=True)
    with archivo.open("a", encoding="utf-8") as salida:
        salida.write(json.dumps(entrada, ensure_ascii=False) + "\n")


def _destino(evento: str, args: tuple):
    """El host al que apunta el evento, o None si no hay nada que revisar."""
    if evento in ("socket.connect", "socket.sendto", "socket.sendmsg"):
        conexion, direccion = args[0], args[1]
        if conexion.family not in (socket.AF_INET, socket.AF_INET6) or direccion is None:
            return None  # sockets Unix y similares no salen de la máquina
        return direccion[0]
    if evento in ("socket.getaddrinfo", "socket.gethostbyname", "socket.gethostbyaddr"):
        return args[0]
    return None


def _revisar(evento: str, args: tuple) -> None:
    if not evento.startswith("socket."):
        return
    host = _destino(evento, args)
    if es_local(host):
        return
    destino = host.decode() if isinstance(host, bytes) else str(host)
    try:
        anotar("salida_bloqueada", evento=evento, destino=destino)
    except OSError:
        pass  # si no se puede anotar, se bloquea igual
    raise SalidaBloqueada(f"salida bloqueada: {destino} no es esta máquina")


def instalar(proceso: str, archivo: Path | str | None = None) -> bool:
    """Activa el bloqueo en este proceso. Devuelve False si está apagado."""
    _estado["proceso"] = proceso
    _estado["archivo"] = Path(archivo) if archivo else None
    if not activo():
        return False
    if not _estado["instalado"]:
        sys.addaudithook(_revisar)
        _estado["instalado"] = True
    return True


def intentar(host: str, puerto: int, espera: float = 5.0) -> str:
    """Abre una conexión y la cierra sin enviar datos. Solo para la evidencia."""
    try:
        socket.create_connection((host, puerto), timeout=espera).close()
        return "conectó"
    except SalidaBloqueada:
        return "bloqueado"
    except OSError as e:
        return f"falló: {e}"
