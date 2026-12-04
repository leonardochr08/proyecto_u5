# Registro de decisiones (ADR)

| ADR | Decisión | Estado |
|---|---|---|
| 001 | Ejecución local en JupyterLab, no Colab | Aceptada (sin confirmar con el profesor) |
| 002 | Andamio propio en lugar del cuaderno del Lab 11 | Aceptada |
| 003 | Caso: agente administrativo de ClientDoc Studio, datos sintéticos | Aceptada |
| 004 | LangGraph para el flujo, LangChain para modelo y herramientas | Aceptada |
| 005 | Datos y memoria en RAM (demo local) | Aceptada (modificada por 016) |
| 006 | Niveles de herramientas y aprobación humana | Aceptada |
| 007 | Borrar permitido, con aprobación y límites | Aceptada (reemplaza "no borra") |
| 008 | Servicios externos: Gemini, Google Calendar, Gmail | Aceptada (sin confirmar) |
| 009 | Servidor MCP propio con FastMCP | Aceptada (sin confirmar) |
| 010 | Política en código, nodo guardado y bitácora | Aceptada |
| 011 | Trazas con LangSmith | Aceptada |
| 012 | Manejo de secretos con `.env` | Reemplazada por 013 |
| 013 | Secretos con `.envrc` y direnv | Aceptada (modificada por 016) |
| 014 | Dependencias compatibles con el entorno existente | Reemplazada por 015 |
| 015 | Entorno virtual propio del proyecto, registrado como kernel | Aceptada |
| 016 | Búsqueda en el historial con embeddings dentro del servidor MCP | Aceptada (modifica 005 y 013) |
| 017 | Estructura del grafo con aprobación | Aceptada |
| 018 | Herramientas de Google Calendar y Gmail | Aceptada |
| 019 | Nueve casos de prueba con verificación automática | Aceptada |
| 020 | El mismo ataque con y sin controles | Aceptada |

Formato: Estado, Contexto, Decisión, Consecuencias. Si una decisión cambia, se agrega un ADR nuevo o se marca como reemplazada; no se borra el historial.
