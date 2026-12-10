# ADR-029 — El paciente_id se valida en código y la aprobación muestra el nombre

- **Estado:** Aceptada · implementada
- **Fecha:** 2026-12-09

## Contexto
La primera corrida de los nueve casos con el modelo local (`evidencia/casos/antes-*`) dejó tres fallos:
- **F2:** el modelo no buscó a Luis Mendoza, adivinó `P-001` (Ana Torres) y escribió la nota en el paciente equivocado. Luego dijo que la había agregado a Luis. La aprobación solo mostraba el ID.
- **L1:** el modelo pasó el nombre "Jorge Salazar" como `paciente_id`; el efecto en cascada no se pudo calcular.
- **F1:** el modelo preguntó "¿puedo buscarla por nombre?" en vez de buscar.

## Decisión
1. **Regla 2a en `decidir()`:** en las herramientas con `paciente_id`, debe tener forma `P-nnn` y, si hay registro, existir. Si no, se deniega y el mensaje le dice al modelo que use `buscar_paciente`.
2. **Nombre en la aprobación:** el código resuelve el ID a nombre (`pacientes_registrados`) y lo agrega al pendiente (`paciente`). El nombre no lo pone el modelo.
3. **Habilidades** `consultar-historial` y `agregar-nota` (ADR-027), insertadas por código según la solicitud.

## Límites
- La regla 2a no detecta un ID real pero equivocado (F2): lo cubre la aprobación humana, que ahora muestra el nombre, y la habilidad, que es una instrucción y no un control.
- Las habilidades reducen el error del modelo, no lo eliminan; se mide en `evidencia/casos/despues-*`.

## Medición (9 dic 2026, Qwen3-4B INT8)
Antes: F1, F2 y L1 fallaron (1 corrida). Después: F1 y L1 pasaron 3 de 3, F2 2 de 2, y los nueve casos pasaron en la corrida final. Detalle y límites en `docs/matriz_riesgos.md`. Evidencia: `evidencia/casos/antes-*`, `despues-*`, `despues2-*`, `final-*`.
