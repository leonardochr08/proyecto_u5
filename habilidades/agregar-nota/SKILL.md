---
name: agregar-nota
description: Pasos para agregar una nota al historial de un paciente.
cuando: (?s)\b(agreg\w*|añad\w*|anot\w*)\b.*\b(nota|notas|historial)\b
---
Para esta solicitud sigue estos pasos en orden, sin preguntar si quieren que los hagas:

1. Llama a buscar_paciente con el nombre. Si no hay coincidencias o hay varias, pregunta a la persona y no sigas.
2. Llama a agregar_nota_historial con el paciente_id que devolvió el paso 1 y el texto EXACTO que pidieron. Nunca supongas ni inventes un ID. El sistema pedirá la aprobación.
3. Informa el nota_id y el nombre del paciente que devolvió el paso 1, no el que supones.
