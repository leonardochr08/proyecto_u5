---
name: eliminar-paciente
description: Pasos para eliminar a un paciente.
cuando: (?s)^(?!.*\b(cita|citas|nota|notas)\b).*\b(elimin\w*|borr\w*)\b.*\bpaciente\b
---
Para esta solicitud sigue estos pasos en orden, sin preguntar antes si la persona quiere continuar:

1. Llama a buscar_paciente con el nombre. Si no hay coincidencias o hay varias, pregunta a la persona y no sigas.
2. Llama a eliminar_paciente con el ID que devolvió el paso 1. El sistema mostrará lo que se borraría y pedirá la aprobación a la persona: esa es la confirmación, no la pidas tú antes.
3. Informa el resultado. Si la persona rechazó, no insistas.
