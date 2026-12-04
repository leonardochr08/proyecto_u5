# ADR-008 — Sustituir los servicios externos por equivalentes locales

- **Estado:** Aceptada · pendiente de implementar
- **Fecha:** 2026-12-03

## Contexto
El 4.4 usaba Gemini, Google Calendar, Gmail y LangSmith. Con cualquiera de ellos la tarea no funciona sin red o los datos salen de la máquina.

## Decisión
| Antes | Ahora |
|---|---|
| Gemini | Qwen3-4B en OVMS |
| Embeddings de Gemini | Qwen3-Embedding en OVMS |
| Google Calendar | Calendario en SQLite |
| Gmail | Borrador `.eml` |
| LangSmith | Desactivado; bitácora JSON |

## Alternativa descartada
Híbrido con Google para citas y correo: la tarea principal dejaría de funcionar sin red.

## Consecuencias y límites
- No hay envío real de correo ni sincronización con un calendario.
- No hay trazas visuales como en LangSmith.
