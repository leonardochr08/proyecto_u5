# PRD — Tu agente local, demostrado en video (Unidad 5)

- **Estado:** 3 dic 2026. Modelo y embeddings probados; el agente todavía no está migrado.
- **Autor:** Leonardo Chacón Ramírez
- **Base:** agente del 4.4 (ADR-002)
- **Plan:** 3 y 4 de diciembre; el curso cierra el 11 de diciembre
- **Decisiones:** `docs/adr/` · **Mediciones:** `HARDWARE_PLAN.md`

## 1. Problema
- **Situación:** un consultorio usa un agente para buscar pacientes, leer su historial y gestionar citas.
- **Brecha:** en el 4.4 las solicitudes y las notas consultadas iban a Gemini y quedaban en las trazas de LangSmith; las citas (con el nombre, sin datos clínicos) iban a Google Calendar y los correos a Gmail. Sin internet el agente no funcionaba.
- **Impacto:** datos clínicos fuera del control del consultorio y trabajo detenido si falla la red.
- **Necesidad:** hacer las mismas tareas administrativas sin que los datos salgan de la máquina y sin depender de la red.

## 2. Afirmación
**Offline-capable** (ADR-021): después de la preparación, la tarea principal se completa sin red. Pendiente de demostrar.

**Tipo de arquitectura (propuesta):** totalmente local durante el uso; la preparación sí usa la red.

**Por qué un modelo local no basta para la soberanía:** el modelo, el servidor y las bibliotecas los hacen terceros; los datos quedan en disco sin cifrar; la API local no pide llave; y otro programa del equipo podría enviar datos afuera.

**Qué sí sale de la máquina:** durante la preparación, peticiones de descarga a Hugging Face, GitHub y los repositorios de paquetes. Durante el uso, el diseño no prevé ninguna salida; falta comprobarlo, incluida la telemetría de las bibliotecas (se instaló `openvino-telemetry`).

## 3. Datos
Solo sintéticos.

## 4. Tareas
| # | Tarea | Aprobación |
|---|---|---|
| T1 | Buscar un paciente | No |
| T2 | Responder sobre el historial citando la nota | No |
| T3 | Consultar disponibilidad | No |
| T4 | Crear un paciente | Sí |
| T5 | Agregar una nota | Sí |
| T6 | Agendar una cita | Sí |
| T7 | Reagendar una cita | Sí |
| T8 | Guardar un borrador de correo para un paciente registrado | Sí |
| T9 | Eliminar una cita, nota o paciente | Sí |

**Tarea principal del video (propuesta):** buscar a un paciente, revisar su historial y agendarle una cita con aprobación.

**Fuera de alcance:** enviar correo, sincronizar calendarios, diagnosticar, editar notas, datos reales, varios usuarios.

## 5. Arquitectura actual (4.4) y propuesta
```
ACTUAL
Persona -> agente (local) -> Gemini                [nube]
                          -> MCP -> embeddings     [nube]
                          -> Calendar, Gmail       [nube]
                          -> LangSmith             [nube]

PROPUESTA (todo en la laptop)
Persona -> agente LangGraph -- 127.0.0.1:8000 --> OVMS: Qwen3-4B INT8 (CPU)
              |  politica -> aprobacion -> bitacora JSON
              |-> MCP (stdio) -> pacientes, indice -- 127.0.0.1 --> OVMS: embeddings
              |-> calendario SQLite
              |-> borradores .eml
           bloqueo de salida en agente y MCP
```

## 6. Recorrido de una solicitud
1. La persona escribe: "Agenda a Ana Torres el 8 de diciembre a las 17:00".
2. El agente envía mensajes y esquemas de herramientas a OVMS.
3. El modelo pide `buscar_paciente` y `buscar_en_historial` (nivel 1, permitidas); el MCP usa los embeddings para buscar.
4. Pide `consultar_disponibilidad` (nivel 1) sobre el calendario local.
5. Pide `agendar_cita`; la política la escala (nivel 3).
6. La persona ve los argumentos y aprueba o rechaza.
7. Si aprueba, se escribe en SQLite. Cada veredicto queda en la bitácora.
8. El modelo redacta la respuesta.

## 7. Componentes
| # | Componente | En el 4.4 | Objetivo | Estado al 3 dic |
|---|---|---|---|---|
| 1 | Modelo de lenguaje | Nube | Local | Probado en local; sin conectar |
| 2 | Embeddings | Nube | Local | Probado en local; sin conectar |
| 3 | Índice del historial | Local | Local | En el código |
| 4 | Grafo del agente | Local | Local | En el código |
| 5 | Servidor MCP | Local | Local | En el código |
| 6 | Datos de pacientes | Local | Local | En el código |
| 7 | Política | Local | Local | En el código |
| 8 | Aprobación humana | Local | Local | En el código |
| 9 | Calendario | Nube | Local | Pendiente |
| 10 | Correo | Nube | Local (borrador) | Pendiente |
| 11 | Trazas / bitácora | Nube | Local | Pendiente |
| 12 | Bloqueo de salida | No existía | Local | Pendiente |

El conteo final de componentes locales se reporta cuando haya evidencia de cada uno.

## 8. Requisitos
- **RF1.** Nivel 1 sin aprobación; niveles 2 y 3 siempre con aprobación.
- **RF2.** La aprobación muestra los argumentos finales, no un resumen del modelo.
- **RF3.** Si la persona rechaza, no se ejecuta nada.
- **RF4.** La política en código decide cada llamada y registra su veredicto.
- El LLM y los embeddings corren en CPU y escuchan solo en 127.0.0.1.
- El agente no necesita llaves.
- Todo cambio espera aprobación con los argumentos exactos.
- Se instala desde una carpeta limpia siguiendo el README.

## 9. Rúbrica y evidencia
| Sección (puntos) | Evidencia | Estado |
|---|---|---|
| 1. Problema y localidad (15) | §1, §2, §3, perfil de máquina (CPU, GPU, NPU, RAM) | Redactado; falta narrarlo |
| 2. Diseño y hardware (20) | §5, §6, `HARDWARE_PLAN.md`: model card, precisión, runtime, dispositivo, memoria, conversión, tamaños, hipótesis | Mediciones del modelo hechas |
| 3. Demo del agente (25) | Instalar desde el README, arrancar y completar la tarea; terminal y monitor lado a lado; uso del dispositivo y latencia; herramientas, habilidad y aprobación | Pendiente |
| 4. Evidencia y pruebas (20) | Puertos, tarea sin red, bitácora JSON, control de salida; tabla de comportamiento, localidad, hardware y runtime más reproducibilidad; un caso fallido y su arreglo; conteo de componentes; qué no es local y qué no se probó | Solo puertos de OVMS |
| 5. Riesgos y entrega (20) | Matriz con checklist, antes y después, SBOM, paquete verificado en carpeta limpia con hash, política como configuración, habilidad validada, `SOVEREIGNTY.md` con decisión de liberación, 2 aprendizajes y 1 limitación | Matriz inicial |

**Video:** 5 a 8 minutos, narrado por el autor, legible y en el orden de las secciones. Arranque, tarea principal y prueba con red restringida en **una sola toma continua**. Cada sección dice por qué, qué se descartó y qué límite tiene. Antes de grabar se ocultan llaves, tokens y datos personales. En Linux se usa el monitor del sistema en lugar del Administrador de tareas y `ss -ltnp` en lugar de `netstat -ano`, y se explica en el video.

**Entrega:**
- Repositorio de acceso abierto (GitHub o Hugging Face) con README, `env_example` y SBOM; sin modelos, `.env`, llaves ni bitácoras con datos protegidos.
- El README incluye las mismas capturas de lo que se afirma.
- Video MP4 o enlace no listado.
- Enlaces en la portada de `Formato_Reporte_U5` y en la descripción del video.
- Carpeta en la LMS con ID o nombre.

**`SOVEREIGNTY.md` (propuesta de contenido):** activos (modelos, prompts, habilidad, configuración, dependencias), estados del dato (en reposo sin cifrar, en tránsito por HTTP local sin TLS, en uso sin entorno de ejecución confiable) y decisión de liberación.

## 10. Plan
1. Modelo y embeddings locales en el agente.
2. Calendario y borradores locales.
3. Bitácora en archivo y bloqueo de salida.
4. Habilidad `agendar-cita` y política como configuración.
5. Casos con el modelo local y pruebas sin red.
6. README, SBOM, paquete, `SOVEREIGNTY.md`.
7. Video y reporte.

## 11. Por definir
- Qué queda fijo y qué ajustable (ADR-028).
- Formato del paquete (zip, Docker, pip, GitHub o Hugging Face) y del SBOM.
- Confirmar el tipo de arquitectura (§2) y la tarea principal (§4).
- Si las bibliotecas envían telemetría.
- Si OVMS pide llave (`--api_key_file`).
- Fijar la revisión de los modelos.
- Decisión de liberación (va en `SOVEREIGNTY.md`, según la evidencia).
- No se dispone de las láminas 5.1 a 5.4 ni del formato de reporte de la unidad.
