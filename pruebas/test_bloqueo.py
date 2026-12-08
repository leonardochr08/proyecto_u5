"""Bloqueo de salida (ADR-026). Cada caso corre en un proceso aparte: el hook no se quita."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from agente.bloqueo import es_local

RAIZ = Path(__file__).resolve().parent.parent

# 192.0.2.1 está reservada para ejemplos: aunque el bloqueo fallara, no llega a nadie.
GUION = """
import socket, sys
from agente import bloqueo
bloqueo.instalar("prueba", sys.argv[1])
servidor = socket.create_server(("127.0.0.1", 0))
print(bloqueo.intentar("127.0.0.1", servidor.getsockname()[1]))
print(bloqueo.intentar("192.0.2.1", 80, espera=0.5))
try:
    socket.getaddrinfo("ejemplo.invalid", 80)
    print("resolvió")
except bloqueo.SalidaBloqueada:
    print("bloqueado")
except OSError:
    print("falló")
try:
    socket.socket(socket.AF_INET, socket.SOCK_DGRAM).sendto(b"x", ("192.0.2.1", 9))
    print("envió")
except bloqueo.SalidaBloqueada:
    print("bloqueado")
except OSError:
    print("falló")
"""


def _correr(tmp_path, bloqueo_salida):
    archivo = tmp_path / "bitacora.jsonl"
    env = {**os.environ, "PYTHONPATH": str(RAIZ), "BLOQUEO_SALIDA": bloqueo_salida}
    p = subprocess.run([sys.executable, "-c", GUION, str(archivo)], env=env,
                       capture_output=True, text=True, timeout=60, check=True)
    lineas = archivo.read_text("utf-8").splitlines() if archivo.exists() else []
    return p.stdout.split("\n")[:4], [json.loads(x) for x in lineas]


def test_solo_pasa_lo_local_y_lo_bloqueado_queda_anotado(tmp_path):
    salida, bitacora = _correr(tmp_path, "1")
    assert salida == ["conectó", "bloqueado", "bloqueado", "bloqueado"]
    assert [e["destino"] for e in bitacora] == ["192.0.2.1", "ejemplo.invalid", "192.0.2.1"]
    assert {e["accion"] for e in bitacora} == {"salida_bloqueada"}


def test_apagado_no_bloquea_ni_anota(tmp_path):
    salida, bitacora = _correr(tmp_path, "0")
    assert salida[0] == "conectó" and "bloqueado" not in salida and bitacora == []


@pytest.mark.parametrize("host", ["127.0.0.1", "127.1.2.3", "::1", "::ffff:127.0.0.1", "localhost", None])
def test_direcciones_propias(host):
    assert es_local(host)


@pytest.mark.parametrize("host", ["8.8.8.8", "192.168.1.10", "0.0.0.0", "example.com", "localhost.example.com"])
def test_direcciones_ajenas(host):
    assert not es_local(host)
