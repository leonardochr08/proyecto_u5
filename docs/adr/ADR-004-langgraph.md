# ADR-004 — LangGraph para el flujo, LangChain para modelo y herramientas

- **Estado:** Aceptada · heredada del 4.4, ya en el código
- **Fecha:** 2026-12-03

## Contexto
El flujo debe pausarse a media tarea para pedir aprobación y retomar después.

## Decisión
`StateGraph` con `interrupt()`, `Command(resume=...)` y checkpointer por hilo. El grafo recibe el modelo como parámetro, así que cambiar de Gemini a Qwen3 no cambia el grafo.

## Alternativa descartada
`create_agent` de LangChain: no ofrece rutas propias para aprobada, rechazada y denegada.

## Consecuencias y límites
- `PROMPT_SISTEMA` en `grafo.py` habla de enviar correos: habrá que cambiarlo a guardar borradores.
- Más código que un agente prefabricado.
- Al reanudar, el nodo se ejecuta otra vez: nada con efectos va antes de `interrupt()`.
