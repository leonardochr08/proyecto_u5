# ADR-024 — Pesos en INT8, comparado con INT4

- **Estado:** Aceptada · implementada (reemplaza la elección de INT4 del 3 dic)
- **Fecha:** 2026-12-03, revisada 2026-12-07

## Contexto
Hipótesis: con INT4 el agente elegirá las mismas herramientas con menos memoria. El 3 dic se sostuvo en 6 casos de un solo paso (6/6 en ambas), y se eligió INT4.

El 7 dic, con el agente completo, INT4 se detuvo tras la primera herramienta y pidió permiso para hacer la segunda. Cambiar solo la hora escrita en el prompt cambiaba el resultado.

## Decisión
INT8. En una pregunta de dos pasos, con 5 variantes de la hora repetidas 2 veces:

| Medida | INT4 | INT8 |
|---|---|---|
| Llega a `buscar_en_historial` | 4/10 | 10/10 |
| Cita la nota N-001 | 0/10 | 10/10 |

Costo: memoria de `ovms` 8.3 contra 5.0 GiB y respuestas más lentas. Detalle en `HARDWARE_PLAN.md`.

## Alternativas descartadas
- INT4: no encadenó los dos pasos de forma confiable.
- Acortar el prompt (INT4): 0/5 con el actual y 0/5 con el corto.
- Activar el razonamiento (INT4): funcionó en una corrida, pero tardó 139.6 s.
- FP16: no se midió.

## Consecuencias y límites
- Es una sola pregunta; las repeticiones dieron el mismo resultado, así que son 5 entradas distintas. Falta confirmarlo con los casos completos del agente.
- El nombre de este archivo conserva `int4` de la decisión original.
