# ADR-009 — Servidor MCP propio

- **Estado:** Aceptada · heredada del 4.4, ya en el código
- **Fecha:** 2026-12-01

## Contexto
Las herramientas de pacientes e historial se exponen por MCP.

## Decisión
Servidor FastMCP propio como proceso local por stdio (no abre puertos).

## Alternativa descartada
Un servidor MCP público: código de terceros con acceso a los datos.

## Consecuencias y límites
- La política y la aprobación se aplican en el agente; no se confía en el servidor.
