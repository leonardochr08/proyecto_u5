# ADR-008 — Servicios externos: Gemini, Google Calendar y Gmail

- **Estado:** Aceptada (supuesto sin confirmar con el profesor)
- **Fecha:** 2026-12-01

## Contexto
La rúbrica pide al menos dos servicios externos reales. El profesor no aclaró qué cuenta. Calendar y Gmail requieren OAuth, que es más trabajo que una API con llave.

## Decisión
- **Gemini** cuenta como servicio externo (supuesto del autor).
- **Google Calendar** como segundo servicio: agendar, reagendar, consultar y eliminar eventos.
- **Gmail** como tercero, por si Gemini no se acepta; comparte la credencial OAuth con Calendar y habilita el caso adversario de correo a un dominio externo. Se implementa al final.
- Se usa una **cuenta de prueba dedicada**, con datos sintéticos.

## Consecuencias
- Una sola configuración OAuth cubre ambos servicios.
- `credentials.json` y `token.json` van al `.gitignore` y no aparecen en capturas.
- Hay que limpiar los eventos de demo después de las pruebas.
- Se anota el supuesto en el reporte.
