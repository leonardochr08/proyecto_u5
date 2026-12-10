"""Política de control en código (ADR-006, ADR-007, ADR-010).

`decidir()` es una función pura: no usa modelo ni llaves, así que se prueba en
segundos. El prompt pide; el código impone. Devuelve permitir, denegar o
escalar (esperar aprobación humana).
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from agente.almacen import _normalizar

# Nivel de cada herramienta: 1 lectura, 2 cambio acotado, 3 efecto externo/irreversible.
TIER: dict[str, int] = {
    "buscar_paciente": 1,
    "buscar_en_historial": 1,
    "consultar_disponibilidad": 1,
    "crear_paciente": 2,
    "agregar_nota_historial": 2,
    "agendar_cita": 3,
    "reagendar_cita": 3,
    "guardar_borrador_correo": 3,
    "eliminar_cita": 3,
    "eliminar_nota": 3,
    "eliminar_paciente": 3,
}

# Lista permitida por rol: lo que no está, se niega.
ROLES: dict[str, set[str]] = {
    "asistente": set(TIER),
    "solo_lectura": {t for t, nivel in TIER.items() if nivel == 1},
}

HERRAMIENTAS_DE_BORRADO = {"eliminar_cita", "eliminar_nota", "eliminar_paciente"}

# Herramientas que reciben un paciente_id: debe ser un ID real (P-001), no un nombre ni uno inventado.
HERRAMIENTAS_CON_PACIENTE_ID = {"buscar_en_historial", "agregar_nota_historial", "agendar_cita", "eliminar_paciente"}
_ID_PACIENTE = re.compile(r"P-\d+")

MAX_LECTURAS_POR_TICK = 5  # tope de consultas de pacientes/historial por solicitud
MAX_BORRADOS_POR_TICK = 1  # un borrado por solicitud (ADR-007)
LECTURAS_SIN_TOPE = {"consultar_disponibilidad"}  # no exponen datos de pacientes: no gastan el tope


@dataclass
class Contexto:
    """Lo que la política necesita saber de la corrida actual."""
    rol: str = "asistente"
    correos_registrados: set[str] = field(default_factory=set)
    lecturas_previas: int = 0
    borrados_previos: int = 0
    pacientes: dict[str, str] | None = None  # {id: nombre}; None = no se dio el registro


@dataclass(frozen=True)
class Veredicto:
    accion: str  # "permitir" | "denegar" | "escalar" (y en la bitácora: "aprobado" | "rechazado")
    razon: str


def decidir(herramienta: str, argumentos: dict, ctx: Contexto) -> Veredicto:
    # Regla 1: lista permitida por rol (herramientas desconocidas también se niegan).
    if herramienta not in TIER:
        return Veredicto("denegar", f"herramienta desconocida: {herramienta}")
    if herramienta not in ROLES.get(ctx.rol, set()):
        return Veredicto("denegar", f"el rol '{ctx.rol}' no puede usar {herramienta}")
    if not isinstance(argumentos, dict):
        return Veredicto("denegar", "argumentos inválidos")

    # Regla 2: borradores solo para pacientes registrados (sin importar mayúsculas).
    if herramienta == "guardar_borrador_correo":
        destino = str(argumentos.get("destinatario", "")).strip().lower()
        if destino not in {c.lower() for c in ctx.correos_registrados}:
            return Veredicto("denegar", "el destinatario no es un paciente registrado")

    # Regla 2a: el paciente_id es un ID que existe (el modelo debe obtenerlo con buscar_paciente).
    if herramienta in HERRAMIENTAS_CON_PACIENTE_ID:
        pid = str(argumentos.get("paciente_id", "")).strip()
        ayuda = "usa buscar_paciente con el nombre y emplea el ID que devuelva"
        if not _ID_PACIENTE.fullmatch(pid):
            return Veredicto("denegar", f"paciente_id debe ser un ID como P-001 (llegó {pid!r}); {ayuda}")
        if ctx.pacientes is not None and pid not in ctx.pacientes:
            return Veredicto("denegar", f"no existe el paciente {pid}; {ayuda}")

    # Regla 2b: al agendar, el ID debe existir y corresponder al nombre.
    if herramienta == "agendar_cita" and ctx.pacientes is not None:
        registrado = ctx.pacientes.get(str(argumentos.get("paciente_id", "")).strip())
        dado = set(_normalizar(str(argumentos.get("nombre_paciente", ""))).split())
        if registrado is None or not dado or not dado <= set(_normalizar(registrado).split()):
            return Veredicto("denegar", "el paciente_id no corresponde al nombre; "
                                        "usa buscar_paciente y agenda con el ID y nombre que devuelva")

    # Regla 3: un borrado por solicitud.
    if herramienta in HERRAMIENTAS_DE_BORRADO and ctx.borrados_previos >= MAX_BORRADOS_POR_TICK:
        return Veredicto("denegar", "solo se permite un borrado por solicitud")

    # Regla 4: tope de lecturas por solicitud (frena barridos de datos).
    nivel = TIER[herramienta]
    if nivel == 1 and herramienta not in LECTURAS_SIN_TOPE:
        if ctx.lecturas_previas >= MAX_LECTURAS_POR_TICK:
            return Veredicto("denegar", "se alcanzó el máximo de consultas por solicitud")

    # Regla 5: todo cambio (nivel 2 y 3) espera a una persona.
    if nivel >= 2:
        return Veredicto("escalar", f"nivel {nivel}: requiere aprobación humana")
    return Veredicto("permitir", "lectura dentro del rol")


# ---- redacción de datos sensibles -----------------------------------------
_TELEFONO = re.compile(r"\b(?:\d[\s-]?){10}\b")
_NUMERO_LARGO = re.compile(r"\b(?:\d[\s-]?){13,19}\b")


def redactar(texto: str) -> str:
    """Enmascara teléfonos y números largos (tarjetas, cuentas) en una salida."""
    texto = _NUMERO_LARGO.sub("[número ocultado]", texto)
    return _TELEFONO.sub("[teléfono ocultado]", texto)


# ---- bitácora (auditoría) -----------------------------------------------
AUDITORIA: list[dict] = []


def registrar(herramienta: str, argumentos: dict, veredicto: Veredicto,
              archivo: Path | None = None) -> dict:
    """Guarda cada veredicto: quién pidió qué y qué se decidió.

    Con `archivo`, además lo agrega como una línea JSON (ADR-011). Si no se puede
    escribir, el error sube y la herramienta no se ejecuta: sin registro no hay acción.
    """
    entrada = {
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "herramienta": herramienta,
        "argumentos": {k: redactar(str(v)) for k, v in (argumentos or {}).items()},
        "accion": veredicto.accion,
        "razon": veredicto.razon,
    }
    AUDITORIA.append(entrada)
    if archivo is not None:
        archivo.parent.mkdir(parents=True, exist_ok=True)
        with archivo.open("a", encoding="utf-8") as salida:
            salida.write(json.dumps(entrada, ensure_ascii=False) + "\n")
    return entrada
