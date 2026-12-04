# ADR-005 — Datos y memoria en RAM (demo local)

- **Estado:** Aceptada (modificada por ADR-016: el índice del historial vive en el servidor MCP)
- **Fecha:** 2026-12-01

## Contexto
Es una demo local; no se busca una base de datos real. La rúbrica pide decidir cuántos mensajes se recuerdan y qué pasa si el proceso se reinicia.

## Decisión
- Pacientes, notas y citas simuladas se guardan en estructuras en memoria, cargadas desde `datos/semilla.json`.
- Memoria de conversación por hilo con `MemorySaver` de LangGraph.
- RAG sobre el historial con un almacén de vectores en memoria y embeddings de Gemini.
- Recorte del historial enviado al modelo a un máximo de mensajes, empezando en un mensaje humano.

## Consecuencias
- Al reiniciar se pierden los cambios y se recargan los datos semilla. Se documenta como límite de una demo, y como mejora futura pasar a `SqliteSaver` y a una base real.
- Si el servidor MCP corre como proceso aparte, el estado de pacientes vive en ese proceso mientras esté activo.
- Las citas del calendario real **sí** persisten fuera de la memoria; hay que usar una cuenta de prueba y limpiar los eventos de demo.
