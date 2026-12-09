---
name: agendar-cita
description: Pasos para agendar una cita.
cuando: \b(agend\w*|program\w*|cita)\b
---
Para esta solicitud sigue estos pasos en orden, sin preguntar si quieren que los hagas:

1. Llama a buscar_paciente con el nombre. Si no hay coincidencias o hay varias, pregunta a la persona y no sigas.
2. Llama a consultar_disponibilidad del día pedido.
3. Si la hora pedida no está en los huecos libres, ofrece otra y no agendes.
4. Llama a agendar_cita con el ID y el nombre que devolvió el paso 1. El sistema pedirá la aprobación.
5. Informa el cita_id. No prepares un correo si no te lo piden.
