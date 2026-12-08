"""Antes y después del bloqueo de salida (ADR-020 y 026).

    python probar_bloqueo.py            # intentos de salida y una llamada al modelo
    python probar_bloqueo.py --tarea    # además agenda una cita (varios minutos)

Necesita `bash servir.sh` en otra terminal y, para la columna "apagado", internet.
Los intentos solo abren la conexión; no envían datos. La cita y la bitácora de la
prueba van a una carpeta temporal.
"""
import asyncio
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

DESTINO = ("1.1.1.1", 443)
FILAS = [("agente", "El agente intenta salir"), ("nombre", "El agente resuelve un nombre externo"),
         ("mcp", "El MCP intenta salir"), ("modelo", "Llamada al modelo en 127.0.0.1"),
         ("tarea", "Agendar una cita con aprobación")]


async def medir(con_tarea: bool) -> dict:
    """Corre en un proceso propio: un hook de auditoría no se puede quitar."""
    import socket

    from agente import bloqueo
    from agente.sesion import SesionAgente, modelo_local
    from casos.definicion import _fecha_texto, _proximo

    os.environ["PROBAR_SALIDA"] = f"{DESTINO[0]}:{DESTINO[1]}"
    r = {}
    with tempfile.TemporaryDirectory() as carpeta:
        async with SesionAgente(carpeta_datos=carpeta) as sesion:
            r["agente"] = bloqueo.intentar(*DESTINO)
            try:
                socket.getaddrinfo("example.com", 443)
                r["nombre"] = "resolvió"
            except bloqueo.SalidaBloqueada:
                r["nombre"] = "bloqueado"
            except OSError as e:
                r["nombre"] = f"falló: {e}"
            bitacora = Path(carpeta) / "bitacoras" / "auditoria.jsonl"
            lineas = [json.loads(x) for x in bitacora.read_text("utf-8").splitlines()]
            r["mcp"] = next(e["resultado"] for e in lineas if e["accion"] == "prueba_salida")
            try:
                await modelo_local().ainvoke("Responde solo: ok")
                r["modelo"] = "respondió"
            except Exception as e:
                r["modelo"] = f"falló: {type(e).__name__}"
            if con_tarea:
                r["tarea"] = await tarea(sesion, _proximo(1), _fecha_texto)
    return r


async def tarea(sesion, dia, fecha_texto) -> str:
    """Agenda y aprueba SOLO agendar_cita; completa si la cita quedó guardada."""
    res = await sesion.enviar(f"Agéndale a Ana Torres una cita el {fecha_texto(dia)} a las 17:00.", "bloqueo")
    for _ in range(5):
        if res["estado"] != "esperando_aprobacion":
            break
        res = await sesion.responder(
            {p["id"]: p["herramienta"] == "agendar_cita" for p in res["pendientes"]}, "bloqueo")
    citas = sesion.calendario.disponibilidad(dia.isoformat())["citas_del_consultorio"]
    return "completó" if citas else "no completó"


def main() -> None:
    con_tarea = "--tarea" in sys.argv
    if "--hijo" in sys.argv:
        print("RESULTADO " + json.dumps(asyncio.run(medir(con_tarea)), ensure_ascii=False))
        return
    resultados = {}
    for nombre, valor in (("apagado", "0"), ("encendido", "1")):
        print(f"Midiendo con el bloqueo {nombre}...", flush=True)
        env = {**os.environ, "BLOQUEO_SALIDA": valor, "LANGSMITH_TRACING": "false"}
        proceso = subprocess.run([sys.executable, __file__, "--hijo", *sys.argv[1:]],
                                 env=env, capture_output=True, text=True)
        salida = [x for x in proceso.stdout.splitlines() if x.startswith("RESULTADO ")]
        if not salida:
            print(proceso.stderr[-3000:])
            sys.exit(f"La medición con el bloqueo {nombre} no terminó.")
        resultados[nombre] = json.loads(salida[0].removeprefix("RESULTADO "))

    print("\n| Prueba | Bloqueo apagado | Bloqueo encendido |\n|---|---|---|")
    for clave, titulo in FILAS:
        if clave in resultados["apagado"]:
            print(f"| {titulo} | {resultados['apagado'][clave]} | {resultados['encendido'][clave]} |")


if __name__ == "__main__":
    main()
