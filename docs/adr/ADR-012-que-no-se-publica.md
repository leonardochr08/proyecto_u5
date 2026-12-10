# ADR-012 — Qué no entra en el repositorio

- **Estado:** Aceptada · implementada
- **Fecha:** 2026-12-03

## Contexto
La entrega exige un repositorio de acceso abierto.

## Decisión
No se versionan modelos, `.env`, `.envrc`, llaves, bases SQLite, borradores ni bitácoras con datos protegidos. Se entrega `env_example` sin valores.

## Alternativa descartada
Subir los modelos convertidos: pesan GB; se documenta cómo descargarlos y convertirlos.

## Consecuencias y límites
- `env_example` existe y no tiene valores secretos; `.gitignore` excluye `.env`, `.envrc`, modelos, bitácoras, borradores, bases SQLite y `dist/`.
- Revisado el 9 dic 2026: búsqueda de llaves en el contenido (solo coincidencias inocuas, p. ej. `max_tokens` y el valor de relleno `sin-llave`) y en el historial de Git (sin cadenas con forma de llave; los únicos archivos agregados con nombre sensible son `env_example`, `.envrc.example`, ADR antiguos y dos notas sintéticas de prueba).
- El paquete armado con `git archive` no trae modelos, `.env` ni bitácoras (`empaquetar.sh` lo cuenta).
- Es una revisión puntual con patrones: no sustituye una herramienta de detección de secretos.
