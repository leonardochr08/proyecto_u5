# ADR-017 — Estructura del grafo con aprobación

- **Estado:** Aceptada · heredada del 4.4, ya en el código (cambia el modelo: pendiente)
- **Fecha:** 2026-12-03

## Contexto
La aprobación debe repetirse sin efectos al reanudar.

## Decisión
Nodos `agente`, `revisar`, `aprobar` y `ejecutar`; solo `ejecutar` tiene efectos. Máximo 8 turnos del modelo por solicitud y `recursion_limit` de 40. Se envían al modelo hasta 20 mensajes. El modelo pasa a ser Qwen3-4B, temperatura 0 y sin modo de razonamiento.

Se conservan: memoria por hilo con `MemorySaver`; una sola sesión MCP persistente (sin ella, cada llamada arrancaría un servidor nuevo y se perderían los datos); y un modo sin política que existe solo para la comparación `casos/antes_despues.py`.

**Propuesta de conexión (pendiente de confirmar):** `ChatOpenAI` (`langchain-openai`) apuntando a OVMS, sin proxy, y una clase propia de embeddings.

## Alternativa descartada
Un agente de un solo nodo: no separa revisión, aprobación y ejecución.

## Consecuencias y límites
- No se sabe aún si un modelo de 4B completa los flujos de varios pasos.
- Con 4 a 6 s por llamada en las pruebas simples, un flujo largo acumula espera.
