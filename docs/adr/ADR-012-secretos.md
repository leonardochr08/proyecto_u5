# ADR-012 — Manejo de secretos

- **Estado:** Reemplazada por ADR-013 (se cambia `.env` por `.envrc` con direnv; la regla de fondo se mantiene)
- **Fecha:** 2026-12-01

## Contexto
Una API key en el repositorio o en una captura se penaliza.

## Decisión
- Todas las llaves y credenciales viven en `.env` y en archivos de credenciales fuera del control de versiones.
- El repo trae `.env.example` sin valores y un `.gitignore` que excluye `.env`, `credentials.json`, `token.json` y los datos locales.
- Antes de cada captura se revisa que no muestre llaves, tokens, correos reales ni IDs de calendario.
- Antes de subir el repo se revisa su historial buscando llaves.

## Consecuencias
- El README explica cómo crear su propio `.env`.
- Los archivos de evidencia (capturas, trazas exportadas) se revisan antes de incluirlos en el reporte.
