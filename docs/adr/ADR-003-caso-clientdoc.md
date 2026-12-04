# ADR-003 — Caso: agente administrativo de ClientDoc Studio con datos sintéticos

- **Estado:** Aceptada
- **Fecha:** 2026-12-01

## Contexto
El proyecto exige un problema real propio, con alcance escrito y tareas verificables. ClientDoc Studio (antes PatientFile) es el producto de gestión de pacientes y expedientes para consultorios en el que el autor ya trabaja.

## Decisión
El agente atiende solicitudes administrativas: buscar y crear pacientes, consultar y ampliar el historial, agendar, reagendar y eliminar citas. Los datos son sintéticos y viven en memoria.

## Consecuencias
- El historial clínico es información sensible: no se usan datos reales en ningún momento, ni en capturas.
- Las tareas están en la tabla de alcance del PRD (T1 a T9).
- El agente **no** diagnostica ni da consejo médico.
- Este agente es un entregable independiente: se trata como proyecto aislado del resto del trabajo del autor.
