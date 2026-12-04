# ADR-016 — Búsqueda en el historial con embeddings locales

- **Estado:** Aceptada · pendiente de implementar (modelo probado)
- **Fecha:** 2026-12-03

## Contexto
La búsqueda usa embeddings dentro del servidor MCP.

## Decisión
`Qwen3-Embedding-0.6B` INT8 en OVMS, con instrucción solo en la consulta. Prueba del 3 dic (8 notas, 6 consultas): nota correcta en primer lugar 5/6 y entre las 3 primeras 6/6; sin instrucción, 5/6 y 5/6.

## Alternativa descartada
Búsqueda por palabras: no encuentra consultas dichas con otras palabras. Sin instrucción: la peor nota correcta quedó en el puesto 5.

## Consecuencias y límites
- Caso que falla: "problemas digestivos por la noche" deja la nota correcta en segundo lugar.
- Muestra pequeña.
- El agente devuelve 3 notas por defecto.
