# ADR-012 — Qué no entra en el repositorio

- **Estado:** Aceptada · pendiente de implementar
- **Fecha:** 2026-12-03

## Contexto
La entrega exige un repositorio de acceso abierto.

## Decisión
No se versionan modelos, `.env`, `.envrc`, llaves, bases SQLite, borradores ni bitácoras con datos protegidos. Se entrega `env_example` sin valores.

## Alternativa descartada
Subir los modelos convertidos: pesan GB; se documenta cómo descargarlos y convertirlos.

## Consecuencias y límites
- `env_example` todavía no existe (solo `.envrc.example`).
- `.gitignore` tampoco excluye `.env` ni modelos.
- Antes de publicar: buscar llaves en el contenido y en el historial.
- `.gitignore` aún no cubre bitácoras ni borradores.
