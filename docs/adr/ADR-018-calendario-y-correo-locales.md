# ADR-018 — Calendario en SQLite y correo como borrador

- **Estado:** Aceptada · implementada
- **Fecha:** 2026-12-03, revisada 2026-12-07

## Contexto
`google_falso.py` ya imita en memoria las interfaces de Calendar y Gmail.

## Decisión
Servicios locales persistentes con la misma forma de llamada: citas en `datos_locales/agenda.sqlite` (`agente/calendario_local.py`) y correos como `.eml` en `borradores/` (`agente/borradores.py`). Las reglas del calendario no cambian.

La herramienta `enviar_correo` pasa a `guardar_borrador_correo`, para que ni el modelo ni la bitácora digan que algo se envió.

## Alternativa descartada
Conservar el nombre `enviar_correo`: menos cambios, pero describe algo que no ocurre. Reescribir las herramientas con otra interfaz. Un servidor de calendario o correo propio: demasiada instalación.

## Consecuencias y límites
- El correo no se envía.
- No hay invitaciones ni avisos.
- Las citas persisten entre ejecuciones; los pacientes nuevos siguen en memoria. Antes de una demostración conviene borrar `datos_locales/`.
