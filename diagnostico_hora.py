"""¿La hora escrita en el prompt cambia la decisión del modelo?

Repite la misma pregunta fijando la hora. No modifica el agente.
Uso: python diagnostico_hora.py     (con servir.sh corriendo)
"""
import asyncio
import os
import time

os.environ["LANGSMITH_TRACING"] = "false"

from agente import grafo  # noqa: E402
from agente.sesion import MODELO_POR_DEFECTO, SesionAgente  # noqa: E402

PREGUNTA = "Busca a Ana Torres y dime qué dice su historial sobre dolor de espalda."
# 14:07 y 14:09: tanda que funcionó. 14:16 y 14:18: tanda que falló. None: solo la fecha.
HORAS = ["14:07", "14:09", "14:16", "14:18", None]


def fijar_hora(hora):
    final = f", {hora} en Ciudad de México." if hora else "."
    grafo._prompt_con_fecha = lambda base=grafo.PROMPT_SISTEMA: f"{base}\n\nHoy es lunes 2026-12-07{final}"


async def probar(hilo):
    async with SesionAgente(con_google=False) as sesion:
        inicio = time.perf_counter()
        await sesion.enviar(PREGUNTA, hilo=hilo)
        segundos = time.perf_counter() - inicio
        estado = await sesion.grafo.aget_state({"configurable": {"thread_id": hilo}})
    mensajes = estado.values["messages"]
    usadas = [l["name"] for m in mensajes for l in getattr(m, "tool_calls", None) or []]
    return "buscar_en_historial" in usadas, "N-001" in str(mensajes[-1].content), segundos


async def main():
    print("modelo:", os.environ.get("MODELO_LOCAL", MODELO_POR_DEFECTO))
    for vuelta in (1, 2):
        for hora in HORAS:
            fijar_hora(hora)
            historial, cita, segundos = await probar(f"{hora}-{vuelta}")
            print(f"vuelta {vuelta} | hora {hora or 'sin hora'} | historial={'sí' if historial else 'NO'} "
                  f"| cita={'sí' if cita else 'NO'} | {segundos:.1f} s", flush=True)


asyncio.run(main())
