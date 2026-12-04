# ADR-018 — Herramientas de Google Calendar y Gmail

- **Estado:** Aceptada
- **Fecha:** 2026-12-01

## Contexto
ADR-008 eligió Calendar como segundo servicio externo y Gmail como tercero, con una cuenta de prueba. ADR-013 deja las credenciales OAuth fuera del servidor MCP. La política (ADR-010) ya tenía las reglas de `agendar_cita`, `reagendar_cita`, `eliminar_cita`, `enviar_correo` y `consultar_disponibilidad`.

## Decisión
- **Dónde viven:** en el proceso del agente (`agente/google_servicios.py`), como herramientas de LangChain. Las credenciales OAuth no salen de ese proceso.
- **Permisos OAuth mínimos:** `calendar.events` (crear, editar y borrar eventos) y `gmail.send` (solo enviar; no lee el buzón). El cliente OAuth es de tipo *Desktop app*. La autorización se hace una vez con `python -m agente.google_auth`, y el token se guarda en `secretos/token.json` con permisos 600.
- **Herramientas del modelo:**
  - `consultar_disponibilidad` (nivel 1): huecos de 60 minutos, de lunes a viernes de 9:00 a 19:00 en `America/Mexico_City`, máximo 7 días. También lista las citas del consultorio con su `cita_id`, para poder reagendarlas o eliminarlas sin agregar otra herramienta.
  - `agendar_cita`, `reagendar_cita`, `eliminar_cita` y `enviar_correo` (nivel 3, con aprobación).
- **Herramienta de apoyo** (no la ve el modelo): `ver_cita`, para mostrar la cita actual al aprobar un reagendado o un borrado. En el servidor MCP se agrega `correos_registrados`, que alimenta la regla de destinatarios de la política.
- **Controles en código, además de la política:**
  - Cada cita creada lleva la marca `extendedProperties.private.clientdoc=1` y el `paciente_id`. El agente **solo reagenda o borra eventos con esa marca**; los demás eventos del calendario cuentan como ocupados, pero no se listan ni se pueden tocar.
  - Reagendar hace un `patch` del mismo evento y conserva la duración; nunca borra y crea (ADR-007).
  - Se valida que la cita sea en el futuro, en día hábil, dentro del horario, que no choque con otra y que dure entre 15 y 180 minutos.
  - No se invita al paciente al evento (`sendUpdates="none"`, sin `attendees`). El título solo lleva el nombre; nada del historial clínico va al calendario.
- **Correos:** la política solo permite destinatarios que sean pacientes registrados, consultados en el servidor MCP en el momento de decidir; un paciente recién creado ya cuenta. Por MCP, una lista llega como un bloque de texto por elemento, así que la sesión lee la versión estructurada (`artifact.structured_content`).
- **Fecha actual en el prompt:** el modelo recibe el día y la hora de Ciudad de México en cada turno, para entender "el martes que viene".
- **Limpieza:** `sesion.calendario.limpiar_demo(desde, hasta)` borra solo las citas con la marca del consultorio. No es una herramienta del modelo.

## Consecuencias
- **Prueba con la cuenta real (2026-12-01):** directa contra la API (disponibilidad, agendar, choque detectado, reagendar sobre el mismo evento sin invitados, eliminar y correo) y de punta a punta con Gemini (alta, disponibilidad, agendar, confirmar por correo, reagendar con la cita actual en la aprobación, cancelar). Al final no quedaron citas de demo.
- **La cuenta de prueba debe tener buzón de Gmail.** Una cuenta de Google creada con un correo de Hotmail tiene Calendar, pero Gmail responde `400 Mail service not enabled`. Se usa una cuenta `@gmail.com` dedicada, agregada como *test user*; la de Hotmail solo administra el proyecto de Google Cloud.
- En modo *Testing*, el token caduca a los 7 días: se vuelve a autorizar con `python -m agente.google_auth`.
- Las pruebas usan servicios falsos con la misma forma de llamada que `googleapiclient` (`pruebas/google_falso.py`), sin red ni OAuth.
- `SesionAgente(con_google=False)` deja fuera Calendar y Gmail; la política niega esas herramientas con "no disponible todavía".
- Riesgo que queda: el cuerpo del correo lo redacta el modelo. La política controla el destinatario, no el contenido; el prompt pide no incluir notas clínicas, y la persona ve el cuerpo exacto antes de aprobar. Es un punto para la matriz de riesgos (fuga de datos).
- La pantalla de aprobación muestra los datos tal cual, incluidos los teléfonos; la redacción solo aplica a lo que vuelve al modelo.
