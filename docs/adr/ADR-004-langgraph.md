# ADR-004 — LangGraph para el flujo, LangChain para modelo y herramientas

- **Estado:** Aceptada
- **Fecha:** 2026-12-01

## Contexto
La sección 2 de la rúbrica pide justificar LangChain frente a LangGraph con un requisito no funcional. El flujo debe pausarse a media tarea para pedir aprobación y retomar después, con memoria por hilo.

## Decisión
- LangGraph (`StateGraph`) para el flujo: estado, nodos, aristas condicionales, `interrupt()` y `Command(resume=...)` para la puerta de aprobación, y checkpointer por `thread_id`.
- LangChain para el modelo (`langchain-google-genai`), las herramientas (`@tool`) y los adaptadores MCP.

## Justificación para el reporte
El requisito que decide es **pausar y reanudar con aprobación humana en cada cambio**. LangChain solo obliga a improvisar esa pausa. LangGraph la ofrece con `interrupt` más checkpointer, y permite además rutas propias (aprobada, rechazada, denegada por política).

## Consecuencias
- Más código que `create_agent`, a cambio de gobernar el flujo.
- Al reanudar, el nodo se ejecuta de nuevo desde el principio: todo lo previo a `interrupt()` debe poder repetirse sin efectos.
