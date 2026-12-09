"""Parámetros ajustables del consultorio, leídos de politica.toml (ADR-028).

Solo hay valores sin efecto en seguridad (horario, duraciones, número de notas).
Los controles de seguridad viven en el código (agente/politica.py, agente/bloqueo.py).
Si el archivo tiene un valor absurdo, una clave desconocida o está mal escrito,
se lanza `ConfiguracionInvalida` y el agente no arranca.
"""
from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

RUTA_POR_DEFECTO = Path(__file__).resolve().parent.parent / "politica.toml"
_DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


class ConfiguracionInvalida(ValueError):
    pass


@dataclass(frozen=True)
class Configuracion:
    hora_apertura: int = 9
    hora_cierre: int = 19
    dias_habiles: frozenset[int] = frozenset({0, 1, 2, 3, 4})
    duracion_hueco_minutos: int = 60
    duracion_minima: int = 15
    duracion_maxima: int = 180
    notas_por_defecto: int = 3
    notas_maximas: int = 5

    def texto_dias(self) -> str:
        dias = sorted(self.dias_habiles)
        if dias == list(range(dias[0], dias[-1] + 1)) and len(dias) > 2:
            return f"{_DIAS[dias[0]]} a {_DIAS[dias[-1]]}"
        return ", ".join(_DIAS[d] for d in dias)


def _entero(datos: dict, clave: str, minimo: int, maximo: int, defecto: int) -> int:
    valor = datos.get(clave, defecto)
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise ConfiguracionInvalida(f"{clave} debe ser un número entero (llegó {valor!r}).")
    if not minimo <= valor <= maximo:
        raise ConfiguracionInvalida(f"{clave} debe estar entre {minimo} y {maximo} (llegó {valor}).")
    return valor


def validar(datos: dict) -> Configuracion:
    conocidas = set(Configuracion.__dataclass_fields__)
    desconocidas = set(datos) - conocidas
    if desconocidas:
        raise ConfiguracionInvalida(f"Claves desconocidas: {sorted(desconocidas)}. Válidas: {sorted(conocidas)}.")
    d = Configuracion()
    apertura = _entero(datos, "hora_apertura", 0, 22, d.hora_apertura)
    cierre = _entero(datos, "hora_cierre", 1, 23, d.hora_cierre)
    if cierre <= apertura:
        raise ConfiguracionInvalida(f"hora_cierre ({cierre}) debe ser mayor que hora_apertura ({apertura}).")
    dias = datos.get("dias_habiles", sorted(d.dias_habiles))
    if (not isinstance(dias, list) or not dias or len(set(dias)) != len(dias)
            or not all(isinstance(x, int) and not isinstance(x, bool) and 0 <= x <= 6 for x in dias)):
        raise ConfiguracionInvalida(f"dias_habiles debe ser una lista sin repetidos de números 0 a 6 (llegó {dias!r}).")
    hueco = _entero(datos, "duracion_hueco_minutos", 5, 480, d.duracion_hueco_minutos)
    if hueco > (cierre - apertura) * 60:
        raise ConfiguracionInvalida("duracion_hueco_minutos no cabe en el horario del consultorio.")
    minima = _entero(datos, "duracion_minima", 5, 480, d.duracion_minima)
    maxima = _entero(datos, "duracion_maxima", 5, 480, d.duracion_maxima)
    if minima > maxima:
        raise ConfiguracionInvalida(f"duracion_minima ({minima}) no puede superar duracion_maxima ({maxima}).")
    notas_max = _entero(datos, "notas_maximas", 1, 20, d.notas_maximas)
    notas_def = _entero(datos, "notas_por_defecto", 1, 20, d.notas_por_defecto)
    if notas_def > notas_max:
        raise ConfiguracionInvalida(f"notas_por_defecto ({notas_def}) no puede superar notas_maximas ({notas_max}).")
    return Configuracion(apertura, cierre, frozenset(dias), hueco, minima, maxima, notas_def, notas_max)


def cargar(ruta: Path | str | None = None) -> Configuracion:
    ruta = Path(ruta or os.environ.get("CLIENTDOC_POLITICA") or RUTA_POR_DEFECTO)
    try:
        with ruta.open("rb") as f:
            datos = tomllib.load(f)
    except FileNotFoundError:
        raise ConfiguracionInvalida(f"No existe el archivo de configuración: {ruta}") from None
    except tomllib.TOMLDecodeError as e:
        raise ConfiguracionInvalida(f"{ruta.name} está mal escrito: {e}") from None
    return validar(datos)


@lru_cache(maxsize=1)
def actual() -> Configuracion:
    """Configuración del proceso: se lee una vez, al primer uso."""
    return cargar()
