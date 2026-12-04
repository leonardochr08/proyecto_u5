# ADR-024 — Pesos en INT4, comparado con INT8

- **Estado:** Aceptada · implementada
- **Fecha:** 2026-12-03

## Contexto
Hipótesis: con INT4 el agente elegirá las mismas herramientas con menos memoria.

## Decisión
INT4. Medido el 3 dic: 6/6 en ambas; memoria de `ovms` 5.0 contra 8.3 GiB; tamaño 2.2 contra 3.8 GB (original 7.6 GB). Detalle en `HARDWARE_PLAN.md`.

## Alternativa descartada
INT8: más memoria y más tiempo sin mejorar estos casos. FP16: no se midió.

## Consecuencias y límites
- Qué se pierde al comprimir: precisión en los pesos (en INT4, 90 % de los parámetros en 4 bits y 10 % en 8).
- La hipótesis se sostuvo solo para 6 casos y una corrida.
