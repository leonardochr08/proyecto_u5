# ADR-006 — Niveles de herramientas y aprobación humana

- **Estado:** Aceptada
- **Fecha:** 2026-12-01

## Contexto
Las clases clasifican las herramientas en tres niveles: 1 lectura, 2 cambio acotado, 3 efecto externo o irreversible. Se pidió que todo cambio muestre antes lo que va a hacer y espere aprobación.

## Decisión
| Nivel | Herramientas | Aprobación |
|---|---|---|
| 1 | `buscar_paciente`, `buscar_en_historial`, `consultar_disponibilidad` | No |
| 2 | `crear_paciente`, `agregar_nota_historial` | Sí |
| 3 | `agendar_cita`, `reagendar_cita`, `enviar_correo`, `eliminar_cita`, `eliminar_nota`, `eliminar_paciente` | Sí |

La pantalla de aprobación muestra los **argumentos finales** de la llamada (lo que realmente se ejecutará), no una paráfrasis del modelo.

## Consecuencias
- "Todo con aprobación" se interpreta como todo lo que escribe o cambia algo; las lecturas no cambian nada (confirmado por el autor).
- La aprobación vive en el grafo, no en el servidor MCP.
- Rechazar devuelve el control al agente sin ejecutar nada.
