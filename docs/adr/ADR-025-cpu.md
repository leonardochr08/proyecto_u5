# ADR-025 — Inferencia en CPU

- **Estado:** Aceptada · implementada
- **Fecha:** 2026-12-03

## Contexto
OpenVINO detecta la CPU Intel y una GPU NVIDIA. Sin fijar dispositivo, OVMS puso los embeddings en la GPU.

## Decisión
LLM y embeddings en CPU (`--target_device CPU`).

Por qué:
1. La CPU es el hardware Intel del equipo, que es el que pide el curso.
2. El plugin GPU de OpenVINO soporta actualmente GPU Intel.
3. Con el plazo de entrega, una ruta no soportada añade riesgo de errores difíciles de depurar.

Comprobación: el log de arranque no muestra `recommended device: GPU`.

## Alternativa descartada
GPU NVIDIA: el plugin GPU de OpenVINO soporta actualmente GPU Intel (https://github.com/openvinotoolkit/openvino/issues/37707) y el de NVIDIA va aparte (https://github.com/openvinotoolkit/openvino_contrib/blob/master/modules/nvidia_plugin/README.md). Podría ser más rápida; no se midió.

## Consecuencias y límites
- Mayor latencia esperada.
- La laptop puede sufrir thermal throttling en corridas largas.
