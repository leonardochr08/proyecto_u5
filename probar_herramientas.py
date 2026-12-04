"""Prueba rapida: el modelo local elige la herramienta correcta?  Solo biblioteca estandar.

Uso: python3 probar_herramientas.py [int4|int8]   (con servir.sh corriendo)
"""
import json
import sys
import time
import urllib.request

PRECISION = sys.argv[1] if len(sys.argv) > 1 else "int4"
URL = "http://127.0.0.1:8000/v3/chat/completions"
# Sin proxy: la peticion no debe salir del equipo.
ABRIR = urllib.request.build_opener(urllib.request.ProxyHandler({})).open


def herramienta(nombre, descripcion, **campos):
    return {"type": "function", "function": {
        "name": nombre, "description": descripcion,
        "parameters": {"type": "object",
                       "properties": {k: {"type": "string", "description": v} for k, v in campos.items()},
                       "required": list(campos)}}}


HERRAMIENTAS = [
    herramienta("buscar_paciente", "Busca pacientes por nombre o ID.", consulta="nombre o ID"),
    herramienta("buscar_en_historial", "Busca en las notas del historial de un paciente.",
                paciente_id="p. ej. P-001", consulta="tema a buscar"),
    herramienta("consultar_disponibilidad", "Huecos libres del calendario.", fecha_desde="AAAA-MM-DD"),
    herramienta("agendar_cita", "Agenda una cita.", paciente_id="p. ej. P-001",
                nombre_paciente="nombre", inicio="AAAA-MM-DDTHH:MM"),
    herramienta("agregar_nota_historial", "Agrega una nota al historial.",
                paciente_id="p. ej. P-001", texto="texto de la nota"),
]

CASOS = [
    ("Busca a la paciente Ana Torres.", "buscar_paciente"),
    ("Que dice el historial del paciente P-001 sobre dolor de espalda?", "buscar_en_historial"),
    ("Que horarios libres hay el 2026-12-08?", "consultar_disponibilidad"),
    ("Agenda una cita para Ana Torres (P-001) el 2026-12-08 a las 17:00.", "agendar_cita"),
    ("Agrega al historial del paciente P-002 la nota: refiere mejoria.", "agregar_nota_historial"),
    ("Hola, muchas gracias.", None),
]

aciertos = 0
for texto, esperada in CASOS:
    cuerpo = {
        "model": f"qwen3-4b-{PRECISION}",
        "messages": [
            {"role": "system", "content": "Eres el asistente de un consultorio. Usa las herramientas cuando hagan falta."},
            {"role": "user", "content": texto},
        ],
        "tools": HERRAMIENTAS,
        "temperature": 0,
        "max_tokens": 300,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    peticion = urllib.request.Request(URL, json.dumps(cuerpo).encode(), {"Content-Type": "application/json"})
    t0 = time.perf_counter()
    with ABRIR(peticion, timeout=600) as r:
        mensaje = json.load(r)["choices"][0]["message"]
    segundos = time.perf_counter() - t0
    llamadas = mensaje.get("tool_calls") or []
    obtenida = llamadas[0]["function"]["name"] if llamadas else None
    bien = obtenida == esperada
    aciertos += bien
    print(f"[{'OK' if bien else 'FALLA'}] {segundos:6.1f} s | esperada={esperada} obtenida={obtenida}")
    print("      ", llamadas[0]["function"]["arguments"] if llamadas else (mensaje.get("content") or "")[:150])
print(f"{PRECISION}: {aciertos}/{len(CASOS)}")
