# ADR-011 — Bitácora JSON en lugar de trazas en LangSmith

- **Estado:** Aceptada · implementada el 7 dic
- **Fecha:** 2026-12-03

## Contexto
LangSmith envía solicitudes, respuestas y argumentos a un servicio externo.

## Decisión
`LANGSMITH_TRACING=false` y bitácora local en `bitacoras/auditoria.jsonl`: una línea JSON por veredicto (permitir, denegar, escalar) y por decisión de la persona (aprobado, rechazado). Si no se puede escribir, la herramienta no se ejecuta.

## Alternativa descartada
LangSmith con datos sintéticos: contradice la afirmación de localidad. Un servidor de trazas propio: más piezas que instalar y revisar.

## Consecuencias y límites
- Se pierde la vista por nodo.
- Solo se ocultan teléfonos y números largos: nombres, correos y texto de notas quedan legibles.
- El archivo no está cifrado y se puede editar; git lo ignora.
- No registra el resultado de la ejecución, solo la decisión.
