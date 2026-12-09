"""Habilidades: procedimientos en archivos SKILL.md (ADR-027).

El modelo no las pide (medido: 0 de 3 veces): las inserta el código. Cada
SKILL.md declara en `cuando` una expresión regular; si la solicitud la cumple,
el procedimiento se agrega al prompt de ESA solicitud y la activación queda en
la bitácora. Una habilidad es una instrucción, no un control: los controles son
de la política.
"""
from __future__ import annotations

import re
from pathlib import Path

CARPETA = Path(__file__).resolve().parent.parent / "habilidades"


def leer(ruta: Path) -> dict:
    """Separa el encabezado (`name`, `description`, `cuando`) del cuerpo de un SKILL.md."""
    _, encabezado, cuerpo = ruta.read_text(encoding="utf-8").split("---\n", 2)
    datos = dict(linea.split(": ", 1) for linea in encabezado.splitlines() if ": " in linea)
    return {"nombre": datos["name"].strip(), "descripcion": datos["description"].strip(),
            "cuando": re.compile(datos["cuando"].strip(), re.IGNORECASE), "cuerpo": cuerpo.strip()}


def disponibles(carpeta: Path = CARPETA) -> dict[str, dict]:
    return {h["nombre"]: h for h in map(leer, sorted(carpeta.glob("*/SKILL.md")))}


def activadas(solicitud: str, carpeta: Path = CARPETA) -> list[dict]:
    """Las habilidades que aplican a este texto."""
    return [h for h in disponibles(carpeta).values() if h["cuando"].search(solicitud or "")]


def texto_para_el_prompt(habilidades: list[dict]) -> str:
    return "".join(f"\n\nProcedimiento ({h['nombre']}):\n{h['cuerpo']}" for h in habilidades)
