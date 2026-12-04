# ADR-018 — Calendario en SQLite y correo como borrador

- **Estado:** Aceptada · pendiente de implementar
- **Fecha:** 2026-12-03

## Contexto
`google_falso.py` ya imita en memoria las interfaces de Calendar y Gmail.

## Decisión
Servicios locales persistentes con la misma forma de llamada, para conservar nombres de herramientas, política y aprobación. Citas en SQLite; correos como `.eml`.

## Alternativa descartada
Reescribir las herramientas con otra interfaz: obliga a cambiar política y pruebas. Un servidor de calendario o correo propio: demasiada instalación.

## Consecuencias y límites
- El correo no se envía.
- No hay invitaciones ni avisos.
