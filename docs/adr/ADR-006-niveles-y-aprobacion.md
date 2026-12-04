# ADR-006 — Niveles de herramientas y aprobación humana

- **Estado:** Aceptada · heredada del 4.4, ya en el código
- **Fecha:** 2026-12-01

## Contexto
Toda acción que cambie algo debe mostrarse antes y esperar a una persona.

## Decisión
| Nivel | Herramientas | Aprobación |
|---|---|---|
| 1 | `buscar_paciente`, `buscar_en_historial`, `consultar_disponibilidad` | No |
| 2 | `crear_paciente`, `agregar_nota_historial` | Sí |
| 3 | `agendar_cita`, `reagendar_cita`, `enviar_correo`, `eliminar_cita`, `eliminar_nota`, `eliminar_paciente` | Sí |

La aprobación muestra los argumentos finales de la llamada.

## Alternativa descartada
Aprobar solo los borrados: una nota o cita equivocada también causa daño.

## Consecuencias y límites
- `enviar_correo` conserva su nombre aunque en local solo guarde un borrador; el agente debe decir "guardado", no "enviado".
- Muchas aprobaciones pueden llevar a aprobar sin leer.
