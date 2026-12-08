# ADR-027 — Una habilidad: agendar-cita

- **Estado:** Aceptada · implementada el 7 dic; falta medirla
- **Fecha:** 2026-12-03

## Contexto
La demo debe mostrar herramientas o habilidades y la aprobación humana.

## Decisión
Un `SKILL.md` con los pasos para agendar (`habilidades/agendar-cita/`). El prompt lleva solo su nombre y descripción; el modelo pide el texto con `cargar_habilidad` (nivel 1, queda en la bitácora).

El archivo lleva encabezado YAML (`name`, `description`): el agente conoce solo eso hasta que necesita el contenido (divulgación progresiva).

Validación: revisar a mano el texto, comprobar que solo mencione herramientas existentes y correr un caso de agendado con y sin la habilidad.

## Alternativa descartada
Poner todos los procedimientos en el prompt de sistema: gasta contexto en cada turno. Varias habilidades: no hay tiempo de validarlas.

## Consecuencias y límites
- Añade un turno del modelo y el modelo puede no cargarla o saltarse pasos.
- Un `SKILL.md` es una instrucción al modelo, no un control: los controles siguen en la política.

## Medición 1: el modelo decide cargarla (8 dic 2026)
`python comparar_habilidad.py`: 3 solicitudes con y sin la habilidad, una corrida.

| Medida | Sin habilidad | Con habilidad |
|---|---|---|
| Cargó la habilidad | 0/3 | 0/3 |
| Buscó al paciente antes de agendar | 0/3 | 0/3 |
| Consultó disponibilidad antes | 2/3 | 2/3 |
| Dejó la cita correcta | 3/3 | 3/3 |
| Segundos en promedio | 187 | 235 |

Qwen3-4B INT8 no llamó a `cargar_habilidad` en ninguna corrida: anunciarla en el prompt no bastó.
