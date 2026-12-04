# ADR-007 — Borrar con aprobación y límites

- **Estado:** Aceptada · heredada del 4.4, ya en el código
- **Fecha:** 2026-12-01

## Contexto
Borrar es útil pero irreversible.

## Decisión
Un borrado por solicitud, con aprobación que muestra el efecto en cascada. Reagendar actualiza la cita; no borra y crea.

## Alternativa descartada
Prohibir borrar: deja fuera una tarea administrativa real.

## Consecuencias y límites
- Un borrado aprobado no se deshace.
