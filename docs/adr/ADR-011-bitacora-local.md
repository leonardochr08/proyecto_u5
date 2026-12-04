# ADR-011 — Bitácora JSON en lugar de trazas en LangSmith

- **Estado:** Aceptada · pendiente de implementar
- **Fecha:** 2026-12-03

## Contexto
LangSmith envía solicitudes, respuestas y argumentos a un servicio externo.

## Decisión
`LANGSMITH_TRACING=false` y bitácora JSON local con cada veredicto.

## Alternativa descartada
LangSmith con datos sintéticos: contradice la afirmación de localidad. Un servidor de trazas propio: más piezas que instalar y revisar.

## Consecuencias y límites
- Se pierde la vista por nodo.
- `.envrc.example` todavía trae `LANGSMITH_TRACING=true`: hay que cambiarlo.
