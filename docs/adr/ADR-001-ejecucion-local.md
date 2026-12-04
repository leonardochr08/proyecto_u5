# ADR-001 — Todo se ejecuta en la máquina propia

- **Estado:** Aceptada · pendiente de implementar
- **Fecha:** 2026-12-03

## Contexto
La Unidad 5 pide un agente local demostrado en video, con una tarea repetida con la red restringida.

## Decisión
El modelo, los embeddings, el agente, el servidor MCP y los datos corren en la laptop. La red solo se usa en la preparación (descargar paquetes, el servidor y los modelos).

## Alternativa descartada
Dejar el modelo en un servicio en la nube y correr localmente solo el agente: no cumple la unidad.

## Consecuencias y límites
- Mayor latencia que con un servicio en la nube.
- Hoy el modelo y los embeddings ya responden en local; el agente todavía usa Gemini.
