# Registro de decisiones (ADR) — Agente local (Unidad 5)

Los números 001 a 020 se reutilizan con la decisión vigente; los del 021 en adelante son nuevos.

**Aviso sobre el código:** sus comentarios (`ADR-xxx`, `PRD §11`) todavía apuntan a los documentos del 4.4, que están en el commit `053201e`. Cambiaron de tema 002, 012, 013, 014 y 020, y algunos puntos se movieron (por ejemplo, el recorte del historial y los topes están ahora en 017). Los comentarios se actualizarán al migrar el código.

| ADR | Decisión | Estado |
|---|---|---|
| [001](ADR-001-ejecucion-local.md) | Todo se ejecuta en la máquina propia | Aceptada · pendiente de implementar |
| [002](ADR-002-copia-del-4-4.md) | Repositorio nuevo copiado del 4.4 | Aceptada · implementada |
| [003](ADR-003-caso-clientdoc.md) | Caso: agente administrativo de consultorio con datos sintéticos | Aceptada · heredada del 4.4, ya en el código |
| [004](ADR-004-langgraph.md) | LangGraph para el flujo, LangChain para modelo y herramientas | Aceptada · heredada del 4.4, ya en el código |
| [005](ADR-005-datos-locales.md) | Pacientes en memoria; citas, borradores y bitácora en disco | Aceptada · pendiente de implementar |
| [006](ADR-006-niveles-y-aprobacion.md) | Niveles de herramientas y aprobación humana | Aceptada · heredada del 4.4, ya en el código |
| [007](ADR-007-borrado-con-aprobacion.md) | Borrar con aprobación y límites | Aceptada · heredada del 4.4, ya en el código |
| [008](ADR-008-sin-servicios-externos.md) | Sustituir los servicios externos por equivalentes locales | Aceptada · pendiente de implementar |
| [009](ADR-009-mcp-propio.md) | Servidor MCP propio | Aceptada · heredada del 4.4, ya en el código |
| [010](ADR-010-politica-en-codigo.md) | Política en código, nodo guardado y bitácora | Aceptada · heredada del 4.4, ya en el código (bitácora en archivo: pendiente) |
| [011](ADR-011-bitacora-local.md) | Bitácora JSON en lugar de trazas en LangSmith | Aceptada · pendiente de implementar |
| [012](ADR-012-que-no-se-publica.md) | Qué no entra en el repositorio | Aceptada · implementada |
| [013](ADR-013-sin-llaves.md) | El agente local funciona sin llaves | Aceptada · implementada (queda por decidir la llave de OVMS) |
| [014](ADR-014-versiones.md) | Python y versiones | Aceptada · implementada en la conversión; pendiente en el agente |
| [015](ADR-015-entorno-propio.md) | Entorno virtual propio del agente local | Aceptada · pendiente de implementar |
| [016](ADR-016-embeddings-locales.md) | Búsqueda en el historial con embeddings locales | Aceptada · pendiente de implementar (modelo probado) |
| [017](ADR-017-estructura-del-grafo.md) | Estructura del grafo con aprobación | Aceptada · heredada del 4.4, ya en el código (cambia el modelo: pendiente) |
| [018](ADR-018-calendario-y-correo-locales.md) | Calendario en SQLite y correo como borrador | Aceptada · implementada |
| [019](ADR-019-casos-de-prueba.md) | Casos de prueba y tabla de evidencia | Aceptada · pendiente de implementar |
| [020](ADR-020-antes-y-despues.md) | La mitigación se mide antes y después sobre los mismos casos | Aceptada · pendiente de implementar |
| [021](ADR-021-claim-offline-capable.md) | La afirmación es "offline-capable" | Aceptada · prueba sin red hecha; falta la toma del video |
| [022](ADR-022-ovms.md) | OpenVINO Model Server como runtime, solo en 127.0.0.1 | Aceptada · implementada |
| [023](ADR-023-qwen3-4b.md) | Modelo Qwen3-4B | Aceptada · implementada |
| [024](ADR-024-int4.md) | Pesos en INT8, comparado con INT4 | Aceptada · implementada |
| [025](ADR-025-cpu.md) | Inferencia en CPU | Aceptada · implementada |
| [026](ADR-026-bloqueo-de-salida.md) | Bloqueo de conexiones salientes | Aceptada · pendiente de implementar |
| [027](ADR-027-skill-agendar-cita.md) | Una habilidad: agendar-cita | Aceptada · implementada |
| [028](ADR-028-politica-como-configuracion.md) | Política como configuración: fijo y ajustable | Aceptada · implementada |
| [029](ADR-029-paciente-id-validado-y-nombre-en-aprobacion.md) | El paciente_id se valida en código y la aprobación muestra el nombre | Aceptada · implementada |

"Pendiente" significa decidido pero todavía sin código o sin evidencia.
