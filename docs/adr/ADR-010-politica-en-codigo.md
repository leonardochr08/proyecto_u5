# ADR-010 — Política en código, nodo guardado y bitácora

- **Estado:** Aceptada · heredada del 4.4, ya en el código (bitácora en archivo: pendiente)
- **Fecha:** 2026-12-03

## Contexto
El prompt pide y el código impone: un modelo puede ser persuadido.

## Decisión
`decidir()` devuelve permitir, denegar o escalar. Reglas: lista por rol, destinatarios registrados, un borrado y tope de lecturas por solicitud, aprobación en niveles 2 y 3. La salida se redacta antes de volver al modelo.

## Alternativa descartada
Confiar en las instrucciones del prompt.

## Consecuencias y límites
- La bitácora vive hoy en memoria; debe escribirse a un archivo JSON.
- La política controla a quién va un correo, no su contenido.
