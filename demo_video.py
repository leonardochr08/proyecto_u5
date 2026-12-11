"""Demo para el video: dos solicitudes seguidas con aprobación humana.

    python demo_video.py

Necesita `bash servir.sh` en otra terminal. Usa solo 127.0.0.1, así que funciona con el
Wi-Fi apagado. Usa la agenda, los borradores y la bitácora reales de la carpeta del
proyecto (borra datos_locales/, borradores/ y bitacoras/ antes de la toma definitiva).

Solicitud 1: consultar el historial (no pide aprobación).
Solicitud 2: agendar una cita (pide aprobación; tú decides con s o n).
"""
import asyncio
import json
import os
import time

os.environ.setdefault("LANGSMITH_TRACING", "false")

from agente.sesion import SesionAgente  # noqa: E402
from casos.definicion import _fecha_texto, _proximo  # noqa: E402

HILO = "demo-video"


def _linea(titulo: str) -> None:
    print(f"\n{'=' * 70}\n{titulo}\n{'=' * 70}", flush=True)


def _decidir(pendientes: list[dict]) -> dict:
    decision = {}
    for p in pendientes:
        _linea("EL AGENTE PIDE APROBACIÓN")
        print(f"Herramienta: {p['herramienta']}")
        if p.get("paciente"):
            print(f"Paciente:    {p['paciente']}")
        print("Argumentos:  " + json.dumps(p.get("argumentos", {}), ensure_ascii=False))
        respuesta = input("\n¿Apruebas? [s/n]: ").strip().lower()
        decision[p["id"]] = {"aprobado": respuesta.startswith("s"), "motivo": ""}
    return decision


async def pedir(sesion: SesionAgente, solicitud: str) -> None:
    inicio = time.monotonic()
    print(f"\nPersona: {solicitud}\n\n(el modelo local está pensando…)", flush=True)
    r = await sesion.enviar(solicitud, HILO)
    for _ in range(5):
        if r["estado"] != "esperando_aprobacion":
            break
        r = await sesion.responder(_decidir(r["pendientes"]), HILO)
    _linea(f"RESPUESTA DEL AGENTE  ({time.monotonic() - inicio:.0f} s)")
    print(r.get("respuesta") or r)


async def main() -> None:
    dia = _proximo(0)  # próximo lunes
    async with SesionAgente() as sesion:
        _linea("SOLICITUD 1 — consultar historial")
        await pedir(sesion, "¿Qué horario prefiere Ana Torres para sus citas?")
        _linea("SOLICITUD 2 — agendar cita")
        await pedir(sesion, f"Agéndale a Ana Torres una cita el {_fecha_texto(dia)} a las 17:00.")


if __name__ == "__main__":
    asyncio.run(main())
