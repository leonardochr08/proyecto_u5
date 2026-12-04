# ADR-017 — Estructura del grafo con aprobación

- **Estado:** Aceptada
- **Fecha:** 2026-12-01

## Contexto
ADR-004 eligió LangGraph con `interrupt()` y advierte que, al reanudar, el nodo se ejecuta otra vez desde el principio. ADR-006, 007 y 010 fijan qué escala, cuántos borrados se permiten y que toda llamada pasa por `decidir()`. ADR-016 encontró que, sin una sesión persistente, el cliente MCP arranca un servidor nuevo en cada llamada.

## Decisión
- **Cuatro nodos** (`agente/grafo.py`):
  - `agente`: llama a Gemini con el historial recortado a 20 mensajes, empezando en un mensaje humano.
  - `revisar`: aplica `decidir()` a cada llamada y la registra en la bitácora. No tiene efectos ni `interrupt`, así que corre una sola vez.
  - `aprobar`: solo lee (calcula el impacto del borrado con `impacto_eliminar_paciente` o `ver_nota`) y luego hace **un** `interrupt()` con todas las acciones pendientes. Repetirlo al reanudar no cambia nada.
  - `ejecutar`: es el **único** nodo con efectos. Ejecuta lo permitido o aprobado; lo denegado o rechazado se devuelve al modelo como `ToolMessage` con `DENEGADO` o `RECHAZADO`. La salida pasa por `redactar()`.
- **Respuesta de aprobación:** `True`/`False` para todo, o `{tool_call_id: {"aprobado": bool, "motivo": str}}`. La decisión humana también queda en la bitácora (`aprobado`/`rechazado`).
- **Contadores por solicitud** (lecturas, borrados y pasos) que se reinician con cada mensaje humano. Una acción escalada consume cupo aunque luego se rechace: así un rechazo no abre la puerta a un segundo borrado en la misma solicitud.
- **Herramientas del modelo** contra **herramientas de apoyo**: `ver_nota` e `impacto_eliminar_paciente` no se le dan al modelo. Si las pide, la política las niega. Una herramienta de `TIER` que aún no existe (por ejemplo, `agendar_cita` antes de Calendar) se niega con "no disponible todavía".
- **Topes:** 8 turnos del modelo por solicitud; al pasarlos, el estado queda en `bloqueado` con un mensaje claro. `recursion_limit=40` como tope duro.
- **Sesión** (`agente/sesion.py`): abre **una** conexión MCP persistente por stdio, le pasa solo `GOOGLE_API_KEY` y usa un checkpointer `MemorySaver` por `thread_id`. Ofrece `enviar()` y `responder()` para el cuaderno.
- **Modelo:** `gemini-3.5-flash-lite` por defecto; se cambia con `GEMINI_MODEL`. Se eligió porque `gemini-2.5-flash` agotó su cuota gratuita (20 solicitudes al día) durante las pruebas, y 3.5-flash-lite pasó los cinco casos de humo (lectura con cita, agregar nota, borrado rechazado con impacto, alta y nota envenenada). Gemini 3.x ignora `temperature`, así que solo se fija en 0 para modelos 2.x; en 3.x las respuestas pueden variar un poco entre corridas.

## Consecuencias
- El grafo no depende de Gemini ni de MCP. Se prueba con un modelo que sigue un guion y con el servidor MCP en memoria (`pruebas/test_grafo.py`).
- La política y la aprobación no dependen de que el modelo obedezca: en las pruebas, el modelo "obedece" la nota envenenada y aun así solo un borrado llega a aprobación.
- **Cuota:** el nivel gratuito de Gemini limita las solicitudes diarias por modelo (20 en `gemini-2.5-flash`; el de 3.5-flash-lite se ve en https://ai.dev/rate-limit). Cada solicitud del agente usa entre 2 y 4. Hay que planear las corridas de los nueve casos o usar un modelo o plan con más cuota.
- Calendar, Gmail y la regla de destinatarios se conectaron en ADR-018. `revisar` pasó a ser async para consultar los correos registrados en el MCP, e `IMPACTO` define qué se muestra antes de aprobar cada acción.
- **Cierre de la sesión en JupyterLab (corregido el 2026-12-01).** El cliente MCP por stdio usa `anyio`, que exige cerrar la conexión en la misma tarea de asyncio en que se abrió. En JupyterLab cada celda es una tarea distinta, así que `cerrar()` en otra celda fallaba con `RuntimeError: Attempted to exit cancel scope in a different task`. Ahora una tarea en segundo plano es dueña de la conexión: la abre, espera la señal de cierre y la cierra ella misma. Si falla algo después de abrir (por ejemplo, falta el token de Google), el servidor MCP se cierra en lugar de quedar colgado. Lo cubre `pruebas/test_grafo.py::test_abrir_y_cerrar_en_tareas_distintas_como_celdas_de_jupyter`.
