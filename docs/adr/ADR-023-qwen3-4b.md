# ADR-023 — Modelo Qwen3-4B

- **Estado:** Aceptada · implementada
- **Fecha:** 2026-12-03

## Contexto
Se corre en CPU y debe caber en 31 GiB de RAM.

## Decisión
`Qwen/Qwen3-4B` (model card: https://huggingface.co/Qwen/Qwen3-4B), convertido con `optimum-cli`. En 6 casos simples eligió la herramienta correcta 6/6.

Criterio: el modelo más pequeño de los candidatos que complete la tarea.

## Alternativa descartada
Qwen3-8B: más memoria y latencia en CPU. No se midió.

## Consecuencias y límites
- Las pruebas fueron de un paso, con datos explícitos y sin ejecutar herramientas.
- No se fijó la revisión exacta del modelo al descargarlo.
