# SOVEREIGNTY — qué controla este proyecto y qué no (Unidad 5)

Corte: 9 dic 2026. Describe el agente local de ClientDoc con datos **sintéticos**. Lo que no se midió se dice como pendiente.

## 1. Alcance
Afirmación (ADR-021): **offline-capable**. Después de la preparación, la tarea principal se completa sin red. No afirmo "100 % privado" ni que nada pueda salir del equipo. Correr un modelo en local no basta para la soberanía: el modelo, el servidor y las bibliotecas los hacen terceros.

## 2. Activos
| Activo | Origen | Dónde vive | Quién lo puede cambiar | Control actual |
|---|---|---|---|---|
| Pesos de Qwen3-4B (INT8) | Alibaba (Qwen), convertido por mí con `optimum-cli` | `~/u5/models/` | Cualquiera con acceso al disco | SHA-256 en el SBOM. Revisión del original sin fijar. Pesos no auditables |
| Pesos de embeddings (Qwen3-Embedding-0.6B INT8) | Hugging Face, ya convertido | `~/u5/models/` | Igual | SHA-256 en el SBOM. Revisión sin fijar |
| Servidor OVMS 2026.4.1 | Intel (OpenVINO), binario | `~/u5/ovms` | Igual | SHA-256 del paquete verificado en `descargar.sh` |
| Prompt del sistema y habilidades (`SKILL.md`) | Propios | repositorio | Quien tenga el repositorio | Son instrucciones, no controles |
| Política y bloqueo de salida | Propios | `agente/politica.py`, `agente/bloqueo.py` | Quien tenga el repositorio | Pruebas automáticas; el modelo no los puede cambiar |
| Configuración ajustable | Propia | `politica.toml`, `env_example` | Quien tenga el repositorio | Se valida al arrancar; sin firma |
| Dependencias de Python | PyPI | entorno virtual | — | Versiones fijadas en `requirements.txt`; lista completa en `SBOM.cdx.json` |
| Datos (pacientes, notas, citas, borradores, bitácora) | Sintéticos | memoria del MCP, `datos_locales/`, `borradores/`, `bitacoras/` | Cualquier programa del mismo usuario | Fuera de Git; sin cifrar |

## 3. Estados del dato
| Estado | Situación | Protección | Riesgo que queda |
|---|---|---|---|
| En reposo | Agenda (SQLite), borradores `.eml`, bitácora `.jsonl` y modelos en disco, sin cifrar. Las notas viven en memoria y se pierden al reiniciar | Solo datos sintéticos; carpetas fuera de Git | Quien acceda al disco los lee |
| En tránsito | Agente a OVMS por HTTP en `127.0.0.1:8000`, sin TLS y sin llave. Agente a MCP por stdio | Solo escucha en 127.0.0.1 (comprobado con `ss`); bloqueo de salida en el agente y en el MCP | Cualquier programa del equipo puede llamar al modelo (R4) |
| En uso | Los datos están en la memoria de los procesos de Python y de OVMS | Ninguna: no hay entorno de ejecución confiable | Un proceso del mismo usuario podría leer esa memoria |

## 4. Qué sale de la máquina
- **En la preparación (sí sale):** descargas desde GitHub (OVMS), Hugging Face (modelos) y PyPI (paquetes), con internet y sin datos de pacientes.
- **En el uso:** el diseño no prevé ninguna salida. En la prueba sin Wi-Fi (7 dic) el bloqueo registró **0** intentos del agente y del MCP.
- **OVMS (observado desde fuera, 9 dic):** el bloqueo no lo cubre, así que se miró con `ss -tunap` durante 5 minutos, con arranque y una tarea de lectura. Todo lo del proceso fue de `127.0.0.1` (escucha en el 8000 y clientes locales); sin sockets UDP ni conexiones a otras direcciones. Detalle y límites en `evidencia/ovms_conexiones.md`. Es un muestreo de 1 segundo, no una captura de paquetes: no prueba que OVMS nunca envíe telemetría, y su comportamiento en otra circunstancia no se midió. La prueba sin Wi-Fi del 7 dic refuerza que no necesita la red.
- **No verificado:** código nativo de otras bibliotecas que abra su propia conexión (el bloqueo no lo cubre) y cualquier otro programa del equipo.

## 5. Dependencia de terceros
Si Qwen, Hugging Face, Intel o PyPI retiran lo que publicaron, lo ya descargado sigue funcionando, pero no se puede reproducir la preparación. No se auditaron los pesos del modelo ni el código de las bibliotecas. El binario de OVMS y los modelos se verifican por hash, pero esos hashes los calculo yo después de descargar: no los compara una firma del autor, salvo el SHA-256 que Intel publica para OVMS.

## 6. Decisión de liberación
**Se publica** en un repositorio de acceso abierto: código, ADR, documentación, evidencia de los casos (datos sintéticos), `SBOM.cdx.json`, scripts de descarga, conversión y empaquetado, y el hash SHA-256 del paquete verificado.
**No se publica:** modelos (pesan GB; se descargan y convierten con `descargar.sh`), `.env` y `.envrc`, llaves, bitácoras, agenda y borradores generados, y cualquier dato real.

| Opción | Decisión | Por qué |
|---|---|---|
| Repositorio público con el código | Elegida | Lo pide la entrega y el diseño no depende de ocultarlo |
| Subir los modelos convertidos | Descartada | Pesan GB, y habría que respetar licencia y revisión del original |
| Repositorio privado | Descartada | La entrega exige acceso abierto |

Condiciones y riesgos:
- Publicar la política deja ver sus reglas. Se acepta porque los controles no dependen del secreto: son código y se prueban.
- El repositorio no debe usarse con datos reales: no hay cifrado ni autenticación local.
- La licencia de los modelos (Apache-2.0 según sus páginas de origen) se confirma en cada model card antes de publicar.

## 7. Cómo comprobarlo
```bash
sha256sum -c clientdoc-agente-local-u5-*.zip.sha256      # el paquete es el que se publicó
ss -ltnp | grep 8000                                      # OVMS solo en 127.0.0.1
grep -c salida_bloqueada bitacoras/auditoria.jsonl        # intentos de salida del agente y del MCP
python generar_sbom.py                                    # regenera la lista de componentes
```
