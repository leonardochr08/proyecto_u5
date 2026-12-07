"""Comprueba de punta a punta: paciente e historial con el modelo local, sin llaves.

Uso: python comprobar_local.py     (con `bash servir.sh int4` corriendo en otra terminal)
"""
import asyncio
import os
import time

os.environ.pop("GOOGLE_API_KEY", None)
os.environ["LANGSMITH_TRACING"] = "false"

from agente.sesion import SesionAgente  # noqa: E402


async def main():
    async with SesionAgente(con_google=False) as sesion:
        inicio = time.perf_counter()
        r = await sesion.enviar("Busca a Ana Torres y dime qué dice su historial sobre dolor de espalda.", hilo="local-1")
        segundos = time.perf_counter() - inicio
        estado = await sesion.grafo.aget_state({"configurable": {"thread_id": "local-1"}})
        for mensaje in estado.values["messages"]:
            for llamada in getattr(mensaje, "tool_calls", None) or []:
                print("herramienta:", llamada["name"], llamada["args"])
            if mensaje.type == "tool":
                print("   resultado:", str(mensaje.content)[:300])
        print(f"\nestado: {r['estado']} ({segundos:.1f} s)")
        print(r.get("respuesta") or r.get("pendientes"))


asyncio.run(main())
