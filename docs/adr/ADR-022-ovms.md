# ADR-022 — OpenVINO Model Server como runtime, solo en 127.0.0.1

- **Estado:** Aceptada · implementada
- **Fecha:** 2026-12-03

## Contexto
El agente necesita una API con llamadas a herramientas.

## Decisión
OVMS 2026.4.1 (binario, SHA-256 verificado), API compatible con OpenAI en `http://127.0.0.1:8000/v3`, parser `hermes3`. Se fija `--rest_bind_address 127.0.0.1` porque por defecto escucha en 0.0.0.0. Comprobado con `ss`: solo 127.0.0.1:8000.

## Alternativa descartada
OpenVINO GenAI dentro del agente: habría que resolver las llamadas a herramientas. Docker: otra capa que explicar.

## Consecuencias y límites
- Un solo modelo servido lo comparten el agente y el servidor MCP.
- `--allowed_origins` está configurado, pero no se ha probado.
- OVMS informa que la autenticación está desactivada.
- Observado el 9 dic con `ss -tunap` (5 minutos, arranque y una tarea): solo conexiones de `127.0.0.1`; ver `evidencia/ovms_conexiones.md`.
- Es un proceso aparte que hay que arrancar (`servir.sh`).
