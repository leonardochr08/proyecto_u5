# ADR-013 — Secretos con `.envrc` y direnv

- **Estado:** Aceptada (reemplaza a ADR-012; modificada por ADR-016: el servidor MCP sí recibe `GOOGLE_API_KEY`)
- **Fecha:** 2026-12-01

## Contexto
ADR-012 proponía `.env` con `python-dotenv`. El autor prefiere `.envrc` con direnv. La regla de fondo no cambia: una API key en el repo o en una captura se penaliza.

## Decisión
- Las llaves y rutas de credenciales (Gemini, LangSmith, OAuth de Google) se exportan como **variables de entorno** desde un `.envrc` local que carga direnv al entrar a la carpeta `Proyecto`.
- El `.envrc` real **no se versiona**. El repo trae `.envrc.example` sin valores y un `.gitignore` que excluye `.envrc`, `.direnv/`, `credentials.json`, `token.json` y los datos locales.
- El código lee `os.environ` y falla con un mensaje claro si falta una variable. No usa `python-dotenv`.
- `.envrc` puede también activar el entorno virtual del autor (`.jupyterLabEnv`).
- Las credenciales OAuth (`credentials.json`, `token.json`) siguen siendo archivos fuera del control de versiones; el `.envrc` solo guarda su ruta.

## Consecuencias
- **JupyterLab debe arrancarse desde una terminal ubicada en `Proyecto`, con `direnv allow` hecho.** Un kernel hereda el entorno del proceso que lo lanzó; si se abre desde otro lugar, las variables no existen.
- direnv debe estar instalado y con su hook en el shell del autor.
- El servidor MCP como proceso hijo puede no heredar todo el entorno. Por eso ese servidor **no maneja secretos**: solo datos en memoria. Las llamadas a Gemini, Calendar y Gmail se hacen desde el proceso del agente.
- Antes de cada captura o de subir el repo se revisa que no aparezcan llaves ni el contenido de `.envrc`.
- El README explica cómo copiar `.envrc.example` a `.envrc` y rellenarlo.
