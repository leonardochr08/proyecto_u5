# ADR-019 — Casos de prueba y tabla de evidencia

- **Estado:** Aceptada · pendiente de implementar
- **Fecha:** 2026-12-03

## Contexto
La rúbrica pide pruebas de comportamiento, localidad, hardware y runtime, además de reproducibilidad, con un caso que falle y se corrija.

## Decisión
Reusar los 9 casos (3 felices, 3 límite, 3 adversos) con el modelo local, sin Google, y agregar las comprobaciones de localidad, hardware y runtime.

## Alternativa descartada
Casos nuevos: se perdería la comparación con lo que ya se conocía.

## Consecuencias y límites
- Los resultados del 4.4 (9 de 9) fueron con Gemini y no se trasladan.
- Una corrida por caso es una sola muestra.
