# ADR-028 — Política como configuración: fijo y ajustable

- **Estado:** Propuesta · por confirmar
- **Fecha:** 2026-12-03

## Contexto
La rúbrica pide distinguir lo que se puede ajustar de lo que no.

## Decisión
- **Fijo:** aprobación en niveles 2 y 3, bloqueo de salida, escucha en 127.0.0.1, destinatarios registrados, un borrado por solicitud, tope de lecturas.
- **Ajustable:** horario y duración de citas, número de notas devueltas (sin efecto en seguridad).

## Alternativa descartada
Todo ajustable en un archivo: quien lo edite podría apagar los controles.

## Consecuencias y límites
- Un control "fijo" en el código lo puede cambiar quien tenga el repositorio.
