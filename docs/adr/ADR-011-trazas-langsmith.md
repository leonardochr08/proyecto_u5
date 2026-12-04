# ADR-011 — Trazas con LangSmith

- **Estado:** Aceptada
- **Fecha:** 2026-12-01

## Contexto
La sección 4 pide trazas de los nueve casos. La lámina 4.4 menciona LangSmith; la 4.2 menciona otras alternativas, pero no se confirmó si se aceptan.

## Decisión
Se usa LangSmith con la cuenta que el autor ya tiene, activada por variables de entorno. Cada corrida lleva metadatos (caso, tipo, hilo) para filtrar.

## Consecuencias
- No hay que preparar otra herramienta.
- La llave de LangSmith va en `.envrc` (ADR-013); las capturas no la muestran.
- Se guarda una traza por caso y por integración como evidencia.
