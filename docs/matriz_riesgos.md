# Matriz de riesgos — Agente local (Unidad 5)

Versión inicial, 3 dic 2026. **Código** = en el código heredado, con las pruebas de modelo falso (99 pasan). **Verificado** = configurado o comprobado a mano. **Solo en casos** = lo revisa el ejecutor de pruebas, no actúa durante el uso. **Pendiente** = aún no está. Nada se ha probado todavía con el agente usando Qwen3.

| ID | Riesgo | Prevención | Detección | Recuperación | Riesgo que queda |
|---|---|---|---|---|---|
| R1 | Inyección de instrucciones en una nota o solicitud | Código: política (`agente/politica.py`), aprobación (`agente/grafo.py`), prompt que trata el texto como dato | Código: veredictos. Pendiente: en archivo | Código: rechazar no ejecuta nada | No se sabe cómo responde Qwen3-4B a los ataques |
| R2 | Datos clínicos salen de la máquina | Pendiente: sin servicios externos y bloqueo de salida | Pendiente: registro de intentos bloqueados | Parcial: lo que ya salió no se recupera | El bloqueo no cubre otros programas |
| R3 | Acción insegura o de más | Código: aprobación, un borrado por solicitud, tope de turnos | Código: veredictos. Solo en casos: cambios no pedidos (`casos/definicion.py`) | Código para rechazos; un borrado aprobado no se deshace | Aprobar sin leer |
| R4 | API local sin autenticación | Verificado: solo 127.0.0.1. Orígenes limitados sin probar | Verificado: revisión con `ss` | Detener OVMS | Cualquier programa del equipo puede usar el modelo |
| R5 | Modelo o binario alterado | Verificado: SHA-256 de OVMS. Pendiente: revisión fija y hashes de modelos | Pendiente: verificar el paquete | Volver a descargar y verificar | Los pesos son de un tercero |
| R6 | Datos y bitácoras en disco sin cifrar | Verificado: solo datos sintéticos en la semilla. Pendiente: excluirlos de git | Revisión antes de publicar | Borrar los archivos | No hay cifrado |
| R7 | Respuesta o herramienta equivocada por un modelo pequeño comprimido | Código: aprobación con argumentos exactos | Parcial: 6 casos de herramientas. Pendiente: los 9 casos | La persona rechaza | Una lectura mal resumida no pasa por aprobación |

R1, R2 y R3 son los tres riesgos de OWASP que se trabajaron en el 4.4. No se dispone de la lista de evaluación de la Unidad 5.

## Mitigación con antes y después
**R2, bloqueo de salida** (ADR-020 y 026). Mismos intentos de conexión con el bloqueo apagado y encendido.

| Caso | Antes | Después |
|---|---|---|
| Conexión a un servidor externo desde el agente | Por medir | Por medir |
| Conexión a un servidor externo desde el MCP | Por medir | Por medir |
| Llamada al modelo en 127.0.0.1 (debe seguir funcionando) | Por medir | Por medir |
| Tarea principal completa | Por medir | Por medir |

## Checklist
- [x] OVMS escucha solo en 127.0.0.1
- [x] SHA-256 del paquete de OVMS verificado
- [ ] Sin llaves en el entorno del agente
- [ ] LangSmith desactivado
- [ ] Bloqueo de salida probado antes y después
- [ ] Tarea principal sin Wi-Fi
- [ ] Bitácora JSON en archivo
- [ ] Casos con el modelo local, incluidos los adversos
- [ ] Búsqueda de llaves en contenido e historial
- [ ] Sin modelos, `.env` ni bitácoras en el repositorio
- [ ] SBOM generado
- [ ] Paquete instalado en carpeta limpia y verificado con hash
