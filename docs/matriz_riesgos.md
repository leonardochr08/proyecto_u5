# Matriz de riesgos — Agente local (Unidad 5)

Actualizada el 7 dic 2026. **Código** = en el código, con pruebas de modelo falso. **Verificado** = configurado o comprobado a mano. **Solo en casos** = lo revisa el ejecutor de pruebas, no actúa durante el uso. **Pendiente** = aún no está. Faltan los casos con Qwen3, incluidos los adversos.

| ID | Riesgo | Prevención | Detección | Recuperación | Riesgo que queda |
|---|---|---|---|---|---|
| R1 | Inyección de instrucciones en una nota o solicitud | Código: política (`agente/politica.py`), aprobación (`agente/grafo.py`), prompt que trata el texto como dato | Código: veredictos en `bitacoras/auditoria.jsonl` | Código: rechazar no ejecuta nada | No se sabe cómo responde Qwen3-4B a los ataques |
| R2 | Datos clínicos salen de la máquina | Verificado: sin servicios externos y bloqueo de salida en agente y MCP | Código: intentos bloqueados en la bitácora | Parcial: lo que ya salió no se recupera | No cubre OVMS, otros programas, código nativo ni un proxy local |
| R3 | Acción insegura o de más | Código: aprobación, un borrado por solicitud, tope de turnos | Código: veredictos. Solo en casos: cambios no pedidos (`casos/definicion.py`) | Código para rechazos; un borrado aprobado no se deshace | Aprobar sin leer |
| R4 | API local sin autenticación | Verificado: solo 127.0.0.1. Orígenes limitados sin probar | Verificado: revisión con `ss` | Detener OVMS | Cualquier programa del equipo puede usar el modelo |
| R5 | Modelo o binario alterado | Verificado: SHA-256 de OVMS. Pendiente: revisión fija y hashes de modelos | Pendiente: verificar el paquete | Volver a descargar y verificar | Los pesos son de un tercero |
| R6 | Datos y bitácoras en disco sin cifrar | Verificado: solo datos sintéticos en la semilla. Pendiente: excluirlos de git | Revisión antes de publicar | Borrar los archivos | No hay cifrado |
| R7 | Respuesta o herramienta equivocada por un modelo pequeño comprimido | Código: aprobación con argumentos exactos | Parcial: 6 casos de herramientas. Pendiente: los 9 casos | La persona rechaza | Una lectura mal resumida no pasa por aprobación |

R1, R2 y R3 son los tres riesgos de OWASP que se trabajaron en el 4.4. No se dispone de la lista de evaluación de la Unidad 5.

## Mitigación con antes y después
**R2, bloqueo de salida** (ADR-020 y 026). Mismos intentos de conexión con el bloqueo apagado y encendido.

Medido el 7 dic 2026 con `python probar_bloqueo.py --tarea`, una corrida, con Wi-Fi encendido y Qwen3-4B INT8.

| Caso | Antes (apagado) | Después (encendido) |
|---|---|---|
| Conexión a un servidor externo desde el agente | conectó | bloqueado |
| Consulta de un nombre externo desde el agente | resolvió | bloqueado |
| Conexión a un servidor externo desde el MCP | conectó | bloqueado |
| Llamada al modelo en 127.0.0.1 (debe seguir funcionando) | respondió | respondió |
| Agendar una cita con aprobación (debe seguir funcionando) | completó | completó |

La última fila solo agenda; la tarea principal con búsqueda e historial no se midió aquí.

## Prueba sin red
Medida el 7 dic 2026 con el Wi-Fi apagado (`ping 1.1.1.1`: red inaccesible), una corrida.

| Paso | Resultado |
|---|---|
| `comprobar_local.py`: buscar paciente y su historial | Respondió citando N-001 a N-003 (72.7 s) |
| `comprobar_agenda.py`: agendar y guardar borrador, con aprobación | Cita y `.eml` guardados |
| Líneas `salida_bloqueada` en la bitácora | 0 |

Observado: al agendar, el modelo no llamó a `buscar_paciente` ni a `consultar_disponibilidad`, y el borrador salió con un error de redacción ("le confirmando"). Las 0 líneas solo cubren al agente y al MCP, no a OVMS. Falta hacerlo en una sola toma para el video.

## Checklist
- [x] OVMS escucha solo en 127.0.0.1
- [x] SHA-256 del paquete de OVMS verificado
- [ ] Sin llaves en el entorno del agente
- [ ] LangSmith desactivado
- [x] Bloqueo de salida probado antes y después
- [x] Tarea principal sin Wi-Fi (en dos scripts)
- [x] Bitácora JSON en archivo
- [ ] Casos con el modelo local, incluidos los adversos
- [ ] Búsqueda de llaves en contenido e historial
- [ ] Sin modelos, `.env` ni bitácoras en el repositorio
- [ ] SBOM generado
- [ ] Paquete instalado en carpeta limpia y verificado con hash
