# ADR-010 — Política en código, nodo guardado y bitácora

- **Estado:** Aceptada · heredada del 4.4, ya en el código (bitácora en archivo: pendiente)
- **Fecha:** 2026-12-03

## Contexto
El prompt pide y el código impone: un modelo puede ser persuadido.

## Decisión
`decidir()` devuelve permitir, denegar o escalar. Reglas: lista por rol, destinatarios registrados, `paciente_id` acorde al nombre al agendar (agregada el 7 dic: el modelo agendó sin llamar a `buscar_paciente`), un borrado y tope de lecturas por solicitud, aprobación en niveles 2 y 3. La salida se redacta antes de volver al modelo.

## Alternativa descartada
Confiar en las instrucciones del prompt.

## Consecuencias y límites
- La bitácora vive hoy en memoria; debe escribirse a un archivo JSON.
- La política controla a quién va un correo, no su contenido.
- La regla del paciente comprueba que ID y nombre coincidan, no que sea la persona que se pidió; no distingue homónimos.
