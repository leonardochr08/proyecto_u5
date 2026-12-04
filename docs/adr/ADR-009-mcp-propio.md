# ADR-009 — Servidor MCP propio con FastMCP

- **Estado:** Aceptada (supuesto sin confirmar con el profesor)
- **Fecha:** 2026-12-01

## Contexto
La sección 3 exige conectar al menos un servidor MCP. No se aclaró si vale uno público o debe ser propio. MCP estandariza cómo se describe y se llama una herramienta, pero no garantiza que sea segura.

## Decisión
Se escribe un servidor MCP propio con FastMCP que expone las herramientas de pacientes e historial. El agente lo consume con `langchain-mcp-adapters`. Se corre como proceso local (stdio).

## Consecuencias
- Cubre a la vez "herramienta propia" y "MCP", sin depender de un servicio público.
- La política y la aprobación se aplican **en el agente**, antes de llamar al servidor: no se confía en que el servidor sea seguro.
- Las descripciones de las herramientas deben ser precisas y coincidir con las funciones.
- El estado en memoria vive en el proceso del servidor MCP.
