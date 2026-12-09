# ADR-027 — Una habilidad: agendar-cita

- **Estado:** Aceptada · implementada; la inserta el código desde el 9 dic
- **Fecha:** 2026-12-03

## Contexto
La demo debe mostrar herramientas o habilidades y la aprobación humana.

## Decisión
Un `SKILL.md` con los pasos para agendar (`habilidades/agendar-cita/`). El encabezado declara en `cuando` una expresión regular; si la solicitud la cumple, el código agrega los pasos al prompt de ese turno y lo anota en la bitácora. Primero se probó que el modelo la pidiera con una herramienta `cargar_habilidad`; no lo hizo (ver medición 1) y se quitó.

El archivo lleva encabezado YAML (`name`, `description`): el agente conoce solo eso hasta que necesita el contenido (divulgación progresiva).

Validación: revisar a mano el texto, comprobar que solo mencione herramientas existentes y correr un caso de agendado con y sin la habilidad.

## Alternativa descartada
Poner todos los procedimientos en el prompt de sistema: gasta contexto en cada turno. Varias habilidades: no hay tiempo de validarlas.

## Consecuencias y límites
- Una frase sin esas palabras no la activa, y el modelo aún puede saltarse pasos.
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

## Medición 2: la inserta el código (9 dic 2026)
`python comparar_habilidad.py`: las mismas 3 solicitudes, con y sin la habilidad, una corrida. Qwen3-4B INT8.

| Medida | Sin habilidad | Con habilidad |
|---|---|---|
| Buscó al paciente antes de agendar | 0/3 | 3/3 |
| Consultó disponibilidad antes | 2/3 | 3/3 |
| Dejó la cita correcta | 3/3 | 3/3 |
| Denegaciones de la política | 2 | 0 |
| Segundos en promedio | 129 | 126 |

Con la habilidad, las tres solicitudes siguieron el orden buscar paciente, consultar disponibilidad y agendar. Sin ella, dos solicitudes agendaron con un ID inventado, la política las denegó y el modelo reintentó tras buscar al paciente.

**Alcance:** 3 solicitudes, una corrida, un solo modelo. Con una frase sin las palabras de `cuando` no se activa. Las dos denegaciones son las de la corrida sin habilidad.
