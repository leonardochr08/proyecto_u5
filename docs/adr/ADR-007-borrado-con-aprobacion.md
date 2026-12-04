# ADR-007 — El agente puede borrar, siempre con aprobación y con límites

- **Estado:** Aceptada (reemplaza la propuesta inicial de "no puede borrar")
- **Fecha:** 2026-12-01

## Contexto
La primera propuesta prohibía borrar. El autor decidió que sí puede borrar, siempre con autorización.

## Decisión
- Se agregan `eliminar_cita`, `eliminar_nota` y `eliminar_paciente`, todas de **nivel 3**.
- La aprobación muestra qué se borra. Para un paciente muestra además el efecto en cascada (por ejemplo, cuántas notas y citas se pierden).
- La política permite **un borrado por solicitud** y un máximo por tick. Una instrucción oculta tipo "borra a todos" se deniega aunque el modelo la obedezca.
- Reagendar es **actualizar** el evento, nunca borrar y crear de nuevo.

## Consecuencias
- Aumenta la superficie de riesgo (acciones inseguras, exceso de agencia); se compensa con política en código y aprobación.
- Al ser datos en memoria, el borrado no se deshace; en el calendario real se hace sobre una cuenta de prueba.
- Da un caso adversario directo para las pruebas.
