# HARDWARE_PLAN — Agente local (Unidad 5)

Estado: 7 dic 2026. INT4 e INT8 ya medidos; las estimaciones se conservan para compararlas.

## Perfil de la máquina
| Componente | Valor |
|---|---|
| CPU | Intel Core i7-10875H (8 núcleos, 16 hilos) |
| RAM | 31 GiB (21 GiB disponibles al medir); swap 15 GiB |
| GPU | NVIDIA RTX 2070 SUPER Mobile / Max-Q 8 GB (OpenVINO la detecta; no se usa) |
| NPU | No detectada (/dev/accel no existe) |
| Disco libre | 43 GB |
| Sistema | Pop!_OS (Linux x86_64) |

## Decisiones
| Tema | Elección | Motivo | Descartado |
|---|---|---|---|
| Dispositivo | CPU | Es el hardware Intel del equipo; se fija CPU en el LLM y en los embeddings | GPU NVIDIA, NPU |
| Runtime | OVMS (binario) en 127.0.0.1 | API compatible con OpenAI y llamadas a herramientas | OpenVINO GenAI incrustado, Docker |
| Modelo | Qwen3-4B | El más pequeño de los candidatos; menor latencia en CPU | Qwen3-8B |
| Precisión | INT8 (revisada el 7 dic) | Encadena dos herramientas donde INT4 se detenía | INT4, FP16 |
| Embeddings | Qwen3-Embedding-0.6B INT8 | Multilingüe y ya convertido a OpenVINO | Embeddings de Gemini |

## Conversión y tamaño (medido, 3 dic 2026)
Comando: `optimum-cli export openvino --model Qwen/Qwen3-4B --weight-format int4|int8 <carpeta>`
Model card: https://huggingface.co/Qwen/Qwen3-4B

| Modelo | Tamaño en disco |
|---|---|
| Original (Hugging Face) | 7.6 GB |
| OpenVINO INT8 | 3.8 GB |
| OpenVINO INT4 | 2.2 GB |

Conversión hecha con Python 3.10; el 3.11.0rc1 del sistema no es compatible con torch.

## Cuantización aplicada (según NNCF en el log de conversión)
| Versión | Distribución de los pesos | Método |
|---|---|---|
| INT4 | 90 % de los parámetros en int4 simétrico, grupos de 128 (252 de 254 capas); 10 % en int8 asimétrico por canal (1 capa) | AWQ sin datos |
| INT8 | 100 % en int8 asimétrico por canal (253 de 254 capas) | Compresión de pesos |

Pérdida de calidad: en los 6 casos de herramientas no se observó diferencia (ver mediciones). Falta probar con los casos completos del agente.

## Estimación de memoria (estimado)
Qwen3-4B: 36 capas, 8 cabezas KV de 128, unos 4 mil millones de parámetros.

| Parte | INT4 | INT8 |
|---|---|---|
| Pesos del LLM | 2 a 2.5 GB | 4 a 4.5 GB |
| Caché KV reservada (--cache_size 2) | 2 GB | 2 GB |
| Embeddings | ~1 GB | ~1 GB |
| Servidor y agente | ~1 GB | ~1 GB |
| Total | ~6 a 6.5 GB | ~8 a 8.5 GB |

Cabe en los 21 GiB disponibles, por lo que no se propone opción en la nube.

## Mediciones INT4 vs INT8 (3 dic 2026, CPU)
Método: `probar_herramientas.py` (6 casos de un solo paso, temperatura 0, sin modo de razonamiento), una corrida por precisión. Memoria: RSS del proceso `ovms` (`ps -o rss=`) al terminar la prueba; incluye LLM, embeddings, caché y servidor, no el agente.

| Medida | INT4 | INT8 |
|---|---|---|
| Herramienta correcta | 6/6 | 6/6 |
| Memoria de ovms (RSS) | 5.0 GiB (5.4 GB) | 8.3 GiB (8.9 GB) |
| Primer caso | 12.5 s | 12.2 s |
| Suma de los otros 5 casos | 20.4 s | 29.6 s |

| Caso (herramienta esperada) | INT4 | INT8 |
|---|---|---|
| buscar_paciente | 12.5 s | 12.2 s |
| buscar_en_historial | 4.4 s | 6.2 s |
| consultar_disponibilidad | 3.9 s | 5.5 s |
| agendar_cita | 6.0 s | 9.0 s |
| agregar_nota_historial | 4.3 s | 6.5 s |
| ninguna (saludo) | 1.8 s | 2.4 s |

Frente a INT8, INT4 usó 39 % menos memoria y, sin contar el primer caso, 31 % menos tiempo.

Estimado contra medido: INT4 quedó por debajo (6 a 6.5 GB estimados) e INT8 un poco por encima (8 a 8.5 GB). La estimación incluía el agente y la medición no.

## Flujo de dos pasos INT4 vs INT8 (7 dic 2026, CPU)
Método: `diagnostico_hora.py`; agente completo, temperatura 0, sin razonamiento. Pregunta: "Busca a Ana Torres y dime qué dice su historial sobre dolor de espalda." Se fijó la hora del prompt en 5 variantes (14:07, 14:09, 14:16, 14:18 y sin hora), 2 vueltas.

| Medida | INT4 | INT8 |
|---|---|---|
| Llega a `buscar_en_historial` | 4/10 (solo 14:18 y sin hora) | 10/10 |
| Cita la nota N-001 | 0/10 | 10/10 |
| Tiempo cuando completa los dos pasos | 14.6 a 30.3 s | 32.1 a 69.9 s (primera vuelta 51.4 a 69.9; segunda 32.1 a 32.4) |

Cada variante dio el mismo resultado en las dos vueltas. **Alcance:** una sola pregunta y 5 entradas distintas.

## Embeddings en español (3 dic 2026, CPU)
Método: `probar_embeddings.py`; 8 notas sintéticas y 6 consultas con palabras distintas a las de la nota correcta. Vectores de 1024 dimensiones.

| Medida | Sin instrucción | Con instrucción |
|---|---|---|
| Nota correcta en primer lugar | 5/6 | 5/6 |
| Nota correcta entre las 3 primeras | 5/6 | 6/6 |
| Peor puesto | 5 | 2 |
| Margen medio frente a la mejor nota incorrecta | 0.032 | 0.091 |
| Tiempo por consulta | 0.03 a 0.09 s | 0.07 a 0.08 s |

**Decisión:** anteponer la instrucción solo a las consultas, no a las notas. El agente devuelve 3 notas por defecto, así que importa que la correcta quede entre ellas.

**Caso que falla:** con instrucción, "problemas digestivos por la noche" deja la nota de reflujo en segundo lugar (0.493), detrás de la de cefalea (0.507).

**Alcance:** muestra pequeña; con 8 notas, quedar entre las 3 primeras es poco exigente.

## Decisión: inferencia en CPU (3 dic 2026)
**Decisión:** el LLM y los embeddings corren en CPU, fijado con `--target_device CPU` en `servir.sh`.

**Contexto:** en la primera ejecución, OVMS reportó `Available devices for Open VINO: CPU, GPU` y, como no se había fijado dispositivo para los embeddings, eligió GPU. Esa GPU es la NVIDIA: OpenVINO la lista como `NVIDIA GeForce RTX 2070 Super with Max-Q Design (dGPU)` (comprobado con openvino en Python; `nvidia-smi`: 8 GB, driver 580.178.04). Que aparezca en la lista no significa que esté soportada oficialmente.

**Por qué:**
- La CPU es el hardware Intel del equipo, que es el que pide el curso.
- El plugin GPU de OpenVINO soporta actualmente GPU Intel (https://github.com/openvinotoolkit/openvino/issues/37707). El plugin para NVIDIA va aparte y no viene en la distribución de Intel (https://github.com/openvinotoolkit/openvino_contrib/blob/master/modules/nvidia_plugin/README.md).
- Con el plazo de entrega, usar una ruta no soportada añade riesgo de errores difíciles de depurar.

**Alternativa descartada:** inferencia en GPU. Podría ser más rápida; no se midió.

**Consecuencia:** mayor latencia esperada. Se medirá y se reportará como limitación.

**Cómo se comprueba:** en el log de arranque no debe aparecer `recommended device: GPU`.

## Hipótesis
Si uso INT4 en vez de INT8, el agente seguirá eligiendo la herramienta correcta en los mismos casos y usará menos memoria.
Resultado (3 dic 2026): se sostuvo en casos de un paso: 6/6 en ambas y 5.0 contra 8.3 GiB.
Resultado (7 dic 2026): **no se sostuvo** en un flujo de dos pasos (ver arriba). Por eso se usa INT8.
Alcance: 6 frases de un paso con datos explícitos y una sola corrida no permiten descartar diferencias de calidad en flujos de varios pasos o con fechas relativas.

## Limitaciones
- CPU de 10.ª generación sin NPU: en INT8, un flujo de dos herramientas tardó entre 32 y 70 s.
- Las pruebas de INT4 e INT8 no ejecutan las herramientas: solo revisan cuál elige el modelo.
- Al ser una laptop, las ejecuciones largas pueden sufrir thermal throttling.
