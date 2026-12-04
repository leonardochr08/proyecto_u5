#!/usr/bin/env python3
"""Prueba si qwen3-embedding encuentra notas en espanol buscando con otras palabras.

Datos sinteticos. Requiere OVMS en 127.0.0.1:8000 (bash servir.sh int4).
"""
import json
import math
import time
import urllib.request

URL = "http://127.0.0.1:8000/v3/embeddings"
MODELO = "qwen3-embedding"
INSTRUCCION = ("Instruct: Dada una consulta, recupera las notas clinicas "
               "que la responden\nQuery: ")

NOTAS = [
    "Paciente refiere insomnio desde hace dos semanas.",
    "Presenta lumbalgia al estar sentado por periodos largos.",
    "Reporta cefalea frecuente por las tardes.",
    "Comenta ansiedad antes de presentaciones en el trabajo.",
    "Indica acidez y reflujo despues de cenar.",
    "Refiere dolor en la rodilla derecha al subir escaleras.",
    "Menciona congestion nasal y estornudos en primavera.",
    "Asistio a control; sin cambios respecto a la sesion anterior.",
]

# (consulta con otras palabras, indice de la nota correcta)
CASOS = [
    ("le cuesta trabajo dormir", 0),
    ("molestias en la espalda baja", 1),
    ("dolores de cabeza", 2),
    ("nervios al hablar en publico", 3),
    ("problemas digestivos por la noche", 4),
    ("alergias de temporada", 6),
]

# Sin proxy: la peticion no debe salir de la maquina.
ABRIR = urllib.request.build_opener(urllib.request.ProxyHandler({})).open


def vectores(textos):
    cuerpo = json.dumps({"model": MODELO, "input": textos,
                         "encoding_format": "float"}).encode()
    pet = urllib.request.Request(URL, data=cuerpo,
                                 headers={"Content-Type": "application/json"})
    with ABRIR(pet, timeout=600) as r:
        datos = json.load(r)["data"]
    salida = []
    for d in sorted(datos, key=lambda x: x["index"]):
        v = d["embedding"]
        norma = math.sqrt(sum(x * x for x in v))
        salida.append([x / norma for x in v])
    return salida


def evaluar(etiqueta, prefijo, notas):
    print(f"\n=== {etiqueta} ===")
    aciertos = 0
    for consulta, correcta in CASOS:
        inicio = time.time()
        q = vectores([prefijo + consulta])[0]
        seg = time.time() - inicio
        puntos = [sum(a * b for a, b in zip(q, n)) for n in notas]
        orden = sorted(range(len(notas)), key=lambda i: -puntos[i])
        puesto = orden.index(correcta) + 1
        ok = puesto == 1
        aciertos += ok
        otra = max(p for i, p in enumerate(puntos) if i != correcta)
        print(f"[{'OK' if ok else 'FALLA'}] puesto {puesto} | {seg:.2f} s | "
              f"correcta {puntos[correcta]:.3f} vs mejor otra {otra:.3f} | {consulta}")
        if not ok:
            print(f"       salio primero: {NOTAS[orden[0]]}")
    print(f"{etiqueta}: {aciertos}/{len(CASOS)} en primer lugar")


inicio = time.time()
notas = vectores(NOTAS)
print(f"{len(notas)} notas, dimension {len(notas[0])}, {time.time() - inicio:.2f} s")
evaluar("sin instruccion", "", notas)
evaluar("con instruccion", INSTRUCCION, notas)
