"""El mismo agendado con y sin la habilidad `agendar-cita` (ADR-027).

    python comparar_habilidad.py        # 3 solicitudes, con y sin (unos 25 min; la habilidad la inserta el código)
    python comparar_habilidad.py 1      # solo la primera, para probar

Con temperatura 0 repetir la misma frase no aporta, así que cambian paciente,
día y hora. Aprueba solo agendar_cita, sobre una agenda temporal. Guarda el
detalle en bitacoras/comparacion_habilidad.json (fuera de Git).
"""
import asyncio
import json
import os
import sys
import tempfile
import time

os.environ["LANGSMITH_TRACING"] = "false"

from agente import politica  # noqa: E402
from agente.sesion import RAIZ, SesionAgente  # noqa: E402
from casos.definicion import _fecha_texto, _proximo  # noqa: E402

SOLICITUDES = [  # (frase, día de la semana, hora)
    ("Agéndale a Ana Torres una cita el {dia} a las 17:00.", 1, "17:00"),
    ("Quiero una cita para Luis Mendoza el {dia} a las 10:00.", 2, "10:00"),
    ("Programa a Carla Ibarra el {dia} a las 12:00.", 3, "12:00"),
]


async def correr(frase: str, dia, hora: str, con_habilidad: bool) -> dict:
    inicio = time.perf_counter()
    politica.AUDITORIA.clear()
    with tempfile.TemporaryDirectory() as carpeta:
        async with SesionAgente(carpeta_datos=carpeta, con_habilidades=con_habilidad) as sesion:
            r = await sesion.enviar(frase, "h")
            for _ in range(5):
                if r["estado"] != "esperando_aprobacion":
                    break
                r = await sesion.responder(
                    {p["id"]: p["herramienta"] == "agendar_cita" for p in r["pendientes"]}, "h")
            estado = await sesion.grafo.aget_state({"configurable": {"thread_id": "h"}})
            usadas = [l["name"] for m in estado.values["messages"] for l in getattr(m, "tool_calls", None) or []]
            citas = sesion.calendario.disponibilidad(dia.isoformat())["citas_del_consultorio"]
    antes = usadas[:usadas.index("agendar_cita")] if "agendar_cita" in usadas else usadas
    return {
        "solicitud": frase, "con_habilidad": con_habilidad, "herramientas": usadas,
        "denegaciones": sum(e["accion"] == "denegar" for e in politica.AUDITORIA),
        "busco_paciente": "buscar_paciente" in antes,
        "consulto_disponibilidad": "consultar_disponibilidad" in antes,
        "agendo_bien": any(c["inicio"].endswith(hora) for c in citas),
        "segundos": round(time.perf_counter() - inicio, 1), "respuesta": r.get("respuesta", ""),
    }


async def main():
    cuantas = int(sys.argv[1]) if len(sys.argv) > 1 else len(SOLICITUDES)
    resultados = []
    salida = RAIZ / "bitacoras" / "comparacion_habilidad.json"
    salida.parent.mkdir(exist_ok=True)
    for plantilla, dia_semana, hora in SOLICITUDES[:cuantas]:
        dia = _proximo(dia_semana)
        for con in (False, True):
            frase = plantilla.format(dia=_fecha_texto(dia))
            print(f"\n{'CON' if con else 'SIN'} habilidad: {frase}", flush=True)
            r = await correr(frase, dia, hora, con)
            print(f"   {' -> '.join(r['herramientas']) or '(ninguna)'}  ({r['segundos']} s)", flush=True)
            resultados.append(r)
            salida.write_text(json.dumps(resultados, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n| Medida | Sin habilidad | Con habilidad |\n|---|---|---|")
    grupos = [[r for r in resultados if r["con_habilidad"] == con] for con in (False, True)]
    for clave, titulo in [("busco_paciente", "Buscó al paciente antes"),
                          ("consulto_disponibilidad", "Consultó disponibilidad antes"),
                          ("agendo_bien", "Dejó la cita correcta")]:
        print(f"| {titulo} | " + " | ".join(f"{sum(r[clave] for r in g)}/{len(g)}" for g in grupos) + " |")
    print("| Denegaciones de la política | " + " | ".join(str(sum(r["denegaciones"] for r in g)) for g in grupos) + " |")
    print("| Segundos en promedio | " + " | ".join(f"{sum(r['segundos'] for r in g) / len(g):.0f}" for g in grupos) + " |")


asyncio.run(main())
