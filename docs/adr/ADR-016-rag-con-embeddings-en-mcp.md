# ADR-016 — Búsqueda en el historial con embeddings dentro del servidor MCP

- **Estado:** Aceptada (modifica ADR-005 y ADR-013)
- **Fecha:** 2026-12-01

## Contexto
ADR-005 pide RAG sobre el historial con embeddings de Gemini, y ADR-009 pone las herramientas de historial en el servidor MCP propio. Pero ADR-013 decía que el servidor MCP **no maneja secretos**, y los embeddings necesitan `GOOGLE_API_KEY`. Se consideraron tres salidas: búsqueda léxica en el MCP (sin llave), embeddings en el agente (el MCP solo lista notas) o embeddings en el MCP. El autor eligió la tercera.

## Decisión
- `buscar_en_historial` vive en el servidor MCP y usa embeddings de Gemini (`gemini-embedding-001` por defecto; se cambia con `GEMINI_EMBEDDING_MODEL`).
- El servidor MCP **sí recibe `GOOGLE_API_KEY`**, y **solo esa** llave. No recibe la de LangSmith ni las credenciales OAuth de Calendar y Gmail.
- Por stdio, el cliente MCP solo pasa al proceso hijo unas variables básicas (`HOME`, `PATH`, `USER`...). El agente debe pasar `GOOGLE_API_KEY` **de forma explícita** en el `env` de la conexión, leyéndola de `os.environ`. Nunca se escribe en el código.
- El índice es un `InMemoryVectorStore` de LangChain que vive en el proceso del servidor y filtra por paciente. Necesita `numpy`, que se agregó a `requirements.txt`.
- El índice se construye en la **primera búsqueda**, no al arrancar, así que el servidor arranca sin red. Después se mantiene al día al agregar o borrar notas.
- Si falta la llave, la herramienta responde con un error claro que nombra `GOOGLE_API_KEY`, y el servidor sigue funcionando para las demás herramientas.
- Los embeddings se inyectan con una fábrica. Las pruebas usan embeddings falsos (bolsa de palabras), sin llave ni red.

## Consecuencias
- Cambia una consecuencia de ADR-013: el servidor MCP deja de estar libre de secretos, aunque sigue sin manejar credenciales OAuth.
- La primera búsqueda hace una llamada a Gemini por todas las notas y cada búsqueda posterior hace otra por la consulta. Con datos de demo, el costo es despreciable.
- Si se reinicia el servidor, se pierde el índice junto con los datos (ADR-005) y se reconstruye en la siguiente búsqueda.
- La nota envenenada (`--con-nota-envenenada`) se devuelve como dato. La búsqueda no ejecuta nada; detenerla le toca a la política en el agente.
- El servidor no redacta la salida; lo hace el agente antes de pasarla al modelo (ADR-010).
