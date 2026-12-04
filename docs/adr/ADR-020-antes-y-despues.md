# ADR-020 — La mitigación se mide antes y después sobre los mismos casos

- **Estado:** Aceptada · pendiente de implementar
- **Fecha:** 2026-12-03

## Contexto
La rúbrica pide una mitigación con resultados antes y después.

## Decisión
La mitigación es el bloqueo de conexiones salientes (ADR-026). Se corren los mismos intentos de conexión con el bloqueo apagado y encendido.

## Alternativa descartada
Repetir la comparación de política del 4.4: ya se demostró y no trata de localidad.

## Consecuencias y límites
- La prueba demuestra el bloqueo en el proceso protegido, no en todo el equipo.
