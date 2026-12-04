# ADR-010 — Política en código, nodo de herramientas guardado y bitácora

- **Estado:** Aceptada
- **Fecha:** 2026-12-01

## Contexto
La clase 4.3 insiste en que el prompt pide y el código impone: un modelo puede ser persuadido, y un ticket o una nota pueden contener instrucciones ocultas.

## Decisión
- `decidir()` es una función pura que devuelve **permitir**, **denegar** o **escalar** (esperar aprobación humana).
- Reglas: lista permitida de herramientas por rol; destinatarios de correo solo entre pacientes registrados; un borrado por solicitud; máximo de consultas por tick; todo nivel 2 y 3 escala.
- Un nodo de herramientas guardado revisa cada llamada con `decidir()` antes de ejecutarla.
- La salida de las herramientas se redacta (enmascara datos sensibles) antes de volver al modelo.
- Cada veredicto se guarda en una bitácora (`AUDITORIA`).
- Tope de pasos con `recursion_limit` y estado "bloqueado" si el agente se cicla.

## Consecuencias
- La política se prueba sin modelo y sin llave, con un conjunto de casos que incluye ataques y trabajo normal.
- Sirve de evidencia para la matriz de riesgos: cada celda se puede señalar en el código.
- Se debe medir también el falso positivo: el trabajo normal no debe generar denegaciones.
