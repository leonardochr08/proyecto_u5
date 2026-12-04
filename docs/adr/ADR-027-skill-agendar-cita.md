# ADR-027 — Una habilidad: agendar-cita

- **Estado:** Aceptada · pendiente de implementar
- **Fecha:** 2026-12-03

## Contexto
La demo debe mostrar herramientas o habilidades y la aprobación humana.

## Decisión
Un `SKILL.md` con los pasos para agendar, cargado solo cuando la tarea lo pide.

El archivo lleva encabezado YAML (`name`, `description`): el agente conoce solo eso hasta que necesita el contenido (divulgación progresiva).

Validación (propuesta): revisar a mano el texto, comprobar que solo mencione herramientas existentes y correr un caso de agendado con y sin la habilidad.

## Alternativa descartada
Poner todos los procedimientos en el prompt de sistema: gasta contexto en cada turno. Varias habilidades: no hay tiempo de validarlas.

## Consecuencias y límites
- El agente todavía no tiene código para cargar habilidades.
- Un `SKILL.md` es una instrucción al modelo, no un control: los controles siguen en la política.
