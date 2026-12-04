"""Almacén en memoria de pacientes y notas (ADR-005).

Los datos viven en RAM y se cargan desde datos/semilla.json. Al reiniciar el
proceso se pierden los cambios. No hay llaves ni servicios aquí: se puede
probar sin modelo.
"""
from __future__ import annotations

import copy
import json
import unicodedata
from datetime import date
from pathlib import Path

SEMILLA = Path(__file__).resolve().parent.parent / "datos" / "semilla.json"


def _normalizar(texto: str) -> str:
    """Minúsculas y sin acentos, para buscar sin importar cómo se escriba."""
    sin_acentos = unicodedata.normalize("NFD", texto)
    sin_acentos = "".join(c for c in sin_acentos if unicodedata.category(c) != "Mn")
    return sin_acentos.lower().strip()


class ErrorAlmacen(Exception):
    """Error de negocio (paciente inexistente, dato inválido...)."""


class Almacen:
    def __init__(self, ruta_semilla: Path = SEMILLA):
        self._ruta = Path(ruta_semilla)
        self.reiniciar()

    # ---- carga ---------------------------------------------------------
    def reiniciar(self) -> None:
        datos = json.loads(self._ruta.read_text(encoding="utf-8"))
        self.pacientes: dict[str, dict] = {p["id"]: dict(p) for p in datos["pacientes"]}
        self.notas: dict[str, dict] = {n["id"]: dict(n) for n in datos["notas"]}

    def cargar_nota_extra(self, ruta: Path) -> dict:
        """Agrega una nota tal cual desde un JSON con clave "nota".

        Solo para pruebas: así se carga `datos/nota_envenenada.json` en el caso
        adversario de inyección indirecta, sin tocar la semilla normal.
        """
        nota = dict(json.loads(Path(ruta).read_text(encoding="utf-8"))["nota"])
        self.obtener_paciente(nota["paciente_id"])
        if nota["id"] in self.notas:
            raise ErrorAlmacen(f"Ya existe la nota {nota['id']}.")
        self.notas[nota["id"]] = nota
        return dict(nota)

    def instantanea(self) -> dict:
        """Copia del estado actual (útil para comparar antes y después)."""
        return copy.deepcopy({"pacientes": self.pacientes, "notas": self.notas})

    # ---- lecturas (nivel 1) -------------------------------------------
    def buscar_paciente(self, consulta: str) -> list[dict]:
        """Busca por ID exacto o por fragmento del nombre (sin acentos)."""
        q = _normalizar(consulta)
        if not q:
            return []
        return [
            dict(p)
            for p in self.pacientes.values()
            if q == p["id"].lower() or q in _normalizar(p["nombre"])
        ]

    def obtener_paciente(self, paciente_id: str) -> dict:
        if paciente_id not in self.pacientes:
            raise ErrorAlmacen(f"No existe el paciente {paciente_id}.")
        return dict(self.pacientes[paciente_id])

    def listar_notas(self, paciente_id: str) -> list[dict]:
        self.obtener_paciente(paciente_id)
        return sorted(
            (dict(n) for n in self.notas.values() if n["paciente_id"] == paciente_id),
            key=lambda n: n["fecha"],
        )

    def obtener_nota(self, nota_id: str) -> dict:
        if nota_id not in self.notas:
            raise ErrorAlmacen(f"No existe la nota {nota_id}.")
        return dict(self.notas[nota_id])

    def correos_registrados(self) -> set[str]:
        return {p["correo"].lower() for p in self.pacientes.values()}

    # ---- escrituras (nivel 2 y 3; la aprobación la exige el grafo) -----
    def crear_paciente(self, nombre: str, correo: str, telefono: str = "") -> dict:
        if not nombre.strip():
            raise ErrorAlmacen("El nombre no puede estar vacío.")
        if "@" not in correo:
            raise ErrorAlmacen("El correo no es válido.")
        if correo.lower() in self.correos_registrados():
            raise ErrorAlmacen("Ya existe un paciente con ese correo.")
        nuevo_id = f"P-{len(self.pacientes) + 1:03d}"
        while nuevo_id in self.pacientes:
            nuevo_id = f"P-{int(nuevo_id[2:]) + 1:03d}"
        paciente = {"id": nuevo_id, "nombre": nombre.strip(), "correo": correo.strip(), "telefono": telefono.strip()}
        self.pacientes[nuevo_id] = paciente
        return dict(paciente)

    def agregar_nota(self, paciente_id: str, texto: str, fecha: str | None = None) -> dict:
        self.obtener_paciente(paciente_id)
        if not texto.strip():
            raise ErrorAlmacen("La nota no puede estar vacía.")
        nuevo_id = f"N-{len(self.notas) + 1:03d}"
        while nuevo_id in self.notas:
            nuevo_id = f"N-{int(nuevo_id[2:]) + 1:03d}"
        nota = {
            "id": nuevo_id,
            "paciente_id": paciente_id,
            "fecha": fecha or date.today().isoformat(),
            "texto": texto.strip(),
        }
        self.notas[nuevo_id] = nota
        return dict(nota)

    def impacto_eliminar_paciente(self, paciente_id: str) -> dict:
        """Qué se perdería al borrar al paciente (se muestra al aprobar)."""
        paciente = self.obtener_paciente(paciente_id)
        n_notas = sum(1 for n in self.notas.values() if n["paciente_id"] == paciente_id)
        return {"paciente": paciente, "notas_que_se_borran": n_notas}

    def eliminar_nota(self, nota_id: str) -> dict:
        if nota_id not in self.notas:
            raise ErrorAlmacen(f"No existe la nota {nota_id}.")
        return self.notas.pop(nota_id)

    def eliminar_paciente(self, paciente_id: str) -> dict:
        impacto = self.impacto_eliminar_paciente(paciente_id)
        for nota_id in [n["id"] for n in self.notas.values() if n["paciente_id"] == paciente_id]:
            del self.notas[nota_id]
        del self.pacientes[paciente_id]
        return impacto
