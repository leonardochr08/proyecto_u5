# ADR-002 — Repositorio nuevo copiado del 4.4

- **Estado:** Aceptada · implementada
- **Fecha:** 2026-12-03

## Contexto
El 4.4 ya se entregó y tiene el grafo, la política, la aprobación, el MCP y las pruebas que se necesitan.

## Decisión
Se copia con `git archive HEAD` (solo archivos versionados) a un repositorio nuevo. Se quitan `evidencia/` y `cuadernos/`. Commit base `053201e`; 99 pruebas pasan en la copia.

## Alternativa descartada
Modificar el repositorio del 4.4: alteraría un trabajo entregado. Empezar de cero: no hay tiempo y se perderían las pruebas.

## Consecuencias y límites
- No se hereda el historial de git ni los secretos.
- Quedan restos del 4.4 por actualizar (README, `.envrc.example`, dependencias de Google).
- Las 99 pruebas usan un modelo falso: no demuestran nada sobre el modelo local.
