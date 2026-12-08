"""Habilidades: procedimientos en archivos SKILL.md que el modelo carga cuando los necesita (ADR-027).

El modelo ve siempre solo el nombre y la descripción de cada una (divulgación
progresiva); el texto completo llega cuando llama a `cargar_habilidad`.
Una habilidad es una instrucción, no un control: los controles son de la política.
"""
from __future__ import annotations

from pathlib import Path

from langchain_core.tools import BaseTool, tool

CARPETA = Path(__file__).resolve().parent.parent / "habilidades"


def leer(ruta: Path) -> dict:
    """Separa el encabezado (`name`, `description`) del cuerpo de un SKILL.md."""
    _, encabezado, cuerpo = ruta.read_text(encoding="utf-8").split("---\n", 2)
    datos = dict(linea.split(": ", 1) for linea in encabezado.splitlines() if ": " in linea)
    return {"nombre": datos["name"].strip(), "descripcion": datos["description"].strip(),
            "cuerpo": cuerpo.strip()}


def disponibles(carpeta: Path = CARPETA) -> dict[str, dict]:
    return {h["nombre"]: h for h in map(leer, sorted(carpeta.glob("*/SKILL.md")))}


def aviso_para_el_prompt(carpeta: Path = CARPETA) -> str:
    lineas = [f"- {h['nombre']}: {h['descripcion']}" for h in disponibles(carpeta).values()]
    return ("\n\nHabilidades disponibles. Si una aplica a la solicitud, cárgala con cargar_habilidad "
            "antes de usar cualquier otra herramienta:\n" + "\n".join(lineas))


@tool
def cargar_habilidad(nombre: str) -> str:
    """Devuelve el procedimiento de una habilidad (por ejemplo, "agendar-cita")."""
    habilidad = disponibles().get(nombre.strip())
    if habilidad is None:
        return f"No existe la habilidad {nombre!r}. Disponibles: {', '.join(disponibles())}."
    return habilidad["cuerpo"]


def herramientas_habilidades() -> list[BaseTool]:
    return [cargar_habilidad]
