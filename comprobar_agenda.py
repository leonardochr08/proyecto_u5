"""Agenda una cita y guarda un borrador con el modelo local; tú apruebas cada cambio.

Uso: python comprobar_agenda.py     (con `bash servir.sh` corriendo en otra terminal)
Escribe en datos_locales/ y borradores/ (fuera de Git).
"""
import asyncio
import json
import os
import time

os.environ["LANGSMITH_TRACING"] = "false"

from agente.sesion import RAIZ, SesionAgente  # noqa: E402
from casos.definicion import _fecha_texto, _proximo  # noqa: E402

HILO = "agenda-1"


async def pedir(sesion, texto):
    print(f"\n>>> {texto}")
    inicio = time.perf_counter()
    r = await sesion.enviar(texto, HILO)
    print(f"({time.perf_counter() - inicio:.1f} s)")
    while r["estado"] == "esperando_aprobacion":
        decisiones = {}
        for p in r["pendientes"]:
            print("\nPIDE APROBACIÓN:", p["herramienta"])
            print(json.dumps(p["argumentos"], ensure_ascii=False, indent=2))
            decisiones[p["id"]] = input("¿Aprobar? [s/N] ").strip().lower() == "s"
        inicio = time.perf_counter()
        r = await sesion.responder(decisiones, HILO)
        print(f"({time.perf_counter() - inicio:.1f} s)")
    print(f"\nestado: {r['estado']}\n{r['respuesta']}")


async def main():
    dia = _proximo(1)  # el próximo martes
    async with SesionAgente() as sesion:
        await pedir(sesion, f"Agéndale a Ana Torres una cita el {_fecha_texto(dia)} a las 17:00.")
        await pedir(sesion, "Ahora guarda un borrador de correo para ella confirmando esa cita.")

        estado = await sesion.grafo.aget_state({"configurable": {"thread_id": HILO}})
        usadas = [l["name"] for m in estado.values["messages"] for l in getattr(m, "tool_calls", None) or []]
        print("\n=== comprobación")
        print("herramientas:", " -> ".join(usadas))
        print("citas guardadas:", sesion.calendario.disponibilidad(dia.isoformat())["citas_del_consultorio"])
        print("borradores:", sorted(p.name for p in (RAIZ / "borradores").glob("*.eml")))


asyncio.run(main())
