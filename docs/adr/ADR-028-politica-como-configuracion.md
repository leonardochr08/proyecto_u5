# ADR-028 — Política como configuración: fijo y ajustable

- **Estado:** Aceptada · implementada
- **Fecha:** 2026-12-03 (implementada 2026-12-09)

## Contexto
La rúbrica pide distinguir lo que se puede ajustar de lo que no.

## Decisión
- **Fijo:** aprobación en niveles 2 y 3, bloqueo de salida, escucha en 127.0.0.1, destinatarios registrados, un borrado por solicitud, tope de lecturas.
- **Ajustable:** horario y duración de citas, número de notas devueltas (sin efecto en seguridad). Viven en `politica.toml`; `agente/configuracion.py` lo lee y valida. Un valor absurdo, una clave desconocida o un archivo mal escrito hacen que el agente no arranque y diga cuál. El servidor MCP (otro proceso) lee el mismo archivo.

## Alternativa descartada
Todo ajustable en un archivo: quien lo edite podría apagar los controles.

## Consecuencias y límites
- Un control "fijo" en el código lo puede cambiar quien tenga el repositorio.
- El archivo no está firmado: quien tenga el repositorio puede editarlo, pero solo mueve parámetros sin efecto en seguridad.
- Pruebas: `pruebas/test_configuracion.py` (válido, valores absurdos, cambiar el cierre a las 14:00 rechaza una cita de las 17:00).
