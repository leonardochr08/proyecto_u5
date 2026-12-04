# ADR-005 — Pacientes en memoria; citas, borradores y bitácora en disco

- **Estado:** Aceptada · pendiente de implementar
- **Fecha:** 2026-12-03

## Contexto
En el 4.4 los pacientes vivían en memoria y las citas en Google Calendar. Sin Google, las citas necesitan otro lugar.

## Decisión
- Pacientes y notas: en memoria, cargados de `datos/semilla.json`.
- Citas: SQLite local.
- Correos: borradores `.eml` en una carpeta.
- Bitácora: archivo JSON.
- Índice del historial: `InMemoryVectorStore`.

## Alternativa descartada
Pasar todo a una base de datos: más trabajo sin aportar a lo que se evalúa.

## Consecuencias y límites
- Al reiniciar se pierden los cambios a pacientes, pero no las citas.
- Los archivos en disco no van cifrados.
- Nada de eso se versiona.
