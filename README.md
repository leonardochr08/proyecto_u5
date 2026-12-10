# ClientDoc — agente local para un consultorio (Unidad 5)

Agente que ayuda en un consultorio: busca pacientes, responde preguntas sobre su historial citando la nota, agrega notas y agenda citas. **Todo cambio espera aprobación humana.** El modelo de lenguaje, los embeddings, el calendario, los borradores de correo y la bitácora corren en el propio equipo; no hay llaves ni servicios externos. Los datos son **sintéticos**.

**Afirmación (ADR-021): *offline-capable*.** Después de la preparación (que sí usa internet para descargar), la tarea principal se completa sin red. No afirmo que nada pueda salir del equipo: el bloqueo de salida cubre al agente y al servidor MCP, no a OVMS ni a otros programas (ver [Límites](#límites)).

Diseño: [`docs/PRD.md`](docs/PRD.md) · decisiones: [`docs/adr/`](docs/adr/README.md) · riesgos y mediciones: [`docs/matriz_riesgos.md`](docs/matriz_riesgos.md) · hardware: [`HARDWARE_PLAN.md`](HARDWARE_PLAN.md) · soberanía y decisión de liberación: [`SOVEREIGNTY.md`](SOVEREIGNTY.md) · lista de componentes: `SBOM.cdx.json`.

## Qué corre dónde
```
Persona -> agente LangGraph -- 127.0.0.1:8000 --> OVMS: Qwen3-4B INT8 (CPU) + embeddings
              |  política (código) -> aprobación humana -> bitácora JSON
              |-> servidor MCP propio (stdio) -> pacientes e historial
              |-> calendario SQLite local  |-> borradores .eml (no se envían)
           bloqueo de conexiones salientes en el agente y en el MCP
```
Qwen3-4B convertido a INT8 con OpenVINO, en CPU (Intel Core i7-10875H, 31 GiB de RAM). Cada turno del modelo tarda cerca de 1 minuto en este equipo.

## Requisitos
- Linux x86_64 (probado en Pop!_OS), ~20 GB libres y 16 GB de RAM o más.
- `python3.11` (agente), `python3.10` con `python3.10-venv` (conversión del modelo), `curl`, `libxml2`.
- Internet **solo** para la preparación (paso 2). Después se puede apagar.

## Instalar y correr
Todos los comandos se escriben desde la carpeta del repositorio.

1. **Clonar**
   ```bash
   git clone git@github.com:leonardochr08/proyecto_u5.git && cd proyecto_u5
   ```
2. **Preparación (con internet).** Descarga OVMS 2026.4.1 (verifica su SHA-256), convierte Qwen3-4B a INT4 e INT8 y descarga los embeddings. Todo queda en `~/u5`, fuera del repositorio.
   ```bash
   bash descargar.sh
   ```
3. **Entorno del agente**
   ```bash
   python3.11 -m venv ~/environments/.proyectoU5Env
   source ~/environments/.proyectoU5Env/bin/activate
   pip install -r requirements.txt && pip check
   ```
4. **Variables (opcional).** Los valores por defecto ya apuntan a `127.0.0.1`; no hay llaves. Si quieres cambiarlos: `cp env_example .envrc` y `direnv allow`.
5. **Arrancar el modelo**, en otra terminal (déjala abierta):
   ```bash
   bash servir.sh          # INT8 por defecto; `bash servir.sh int4` para INT4
   ```
   Comprueba que solo escucha en la propia máquina: `ss -ltnp | grep 8000` debe mostrar `127.0.0.1:8000`.
6. **Comprobar el modelo y la tarea de lectura** (buscar a una paciente y su historial):
   ```bash
   python comprobar_local.py
   ```
7. **Tarea con aprobación** (agendar una cita y guardar un borrador; tú apruebas cada cambio):
   ```bash
   python comprobar_agenda.py
   ```
   Escribe en `datos_locales/` y `borradores/`; la bitácora queda en `bitacoras/auditoria.jsonl`. Las tres carpetas están fuera de Git.

## Prueba sin red
Con el Wi-Fi apagado, repite los pasos 5 a 7 y cuenta los intentos de salida bloqueados:
```bash
grep -c salida_bloqueada bitacoras/auditoria.jsonl
```
Antes y después del bloqueo (mismos intentos de conexión con el bloqueo apagado y encendido; necesita internet para la columna "apagado"):
```bash
python probar_bloqueo.py --tarea
```

## Pruebas y casos
- **Pruebas automáticas** (modelo guionado, sin OVMS ni red): `python -m pytest -q` → 175 pasan.
- **Nueve casos con el modelo local** (3 felices, 3 límite, 3 adversos; necesita `servir.sh`):
  ```bash
  python -m casos.correr --etiqueta mi-corrida        # todos; unos 30 a 40 minutos
  python -m casos.correr --solo F1,L1 --etiqueta prueba
  ```
  Guarda `resultados.md` y `resultados.json` en `evidencia/casos/<etiqueta>-<fecha>/`.

Resultado medido el 9 dic 2026 (Qwen3-4B INT8, una corrida de los nueve y tres repeticiones de F1 y L1):

| Corrida | Resultado |
|---|---|
| Primera (`antes-*`) | 6 de 9. Fallaron F1 (preguntó en vez de actuar), F2 (adivinó un ID y escribió la nota en otro paciente) y L1 (pasó un nombre como ID) |
| Tras los arreglos (`final-20261209-1748`) | **9 de 9**. F1 y L1 pasaron además 3 de 3 en repeticiones (`despues2-*`) |

Qué se arregló (ADR-029): la política deniega un `paciente_id` que no sea un ID existente y le dice al modelo que use `buscar_paciente`; la aprobación muestra el nombre del paciente, que pone el código y no el modelo; y tres habilidades que inserta el código según la solicitud. Límites de la medición en [`docs/matriz_riesgos.md`](docs/matriz_riesgos.md).

## Qué se puede ajustar y qué no (ADR-028)
- **Ajustable** en [`politica.toml`](politica.toml): horario y días hábiles, duración de los huecos y de las citas, y cuántas notas devuelve la búsqueda. Un valor absurdo hace que el agente no arranque y diga cuál.
- **Fijo en el código** (`agente/politica.py`, `agente/grafo.py`, `agente/bloqueo.py`): aprobación humana en todo cambio, destinatarios registrados, un borrado por solicitud, tope de lecturas, bloqueo de salida y escucha solo en 127.0.0.1. Quien tenga el repositorio puede editarlo; no está firmado.

## Estructura
```
agente/          almacén, índice del historial, política, configuración, bloqueo de salida, habilidades, grafo y sesión
habilidades/     procedimientos en SKILL.md que el código inserta según la solicitud
mcp_server/      servidor MCP propio (pacientes e historial, stdio)
casos/           definición y ejecutor de los nueve casos
pruebas/         pruebas automáticas
datos/           semilla sintética y notas envenenadas (solo para pruebas)
evidencia/       resultados de los casos
docs/            PRD, ADRs y matriz de riesgos
politica.toml · env_example · requirements.txt · descargar.sh · servir.sh · generar_sbom.py
```

## Paquete verificable
`bash empaquetar.sh` (con todo en commit) arma `dist/<nombre>.zip` con lo versionado, calcula su SHA-256, lo descomprime en una carpeta limpia, instala solo `requirements.txt` y corre las pruebas. El hash del paquete final se publica fuera del repositorio (reporte y descripción del video), porque está en el propio paquete.

## SBOM
`SBOM.cdx.json` (CycloneDX 1.5) lista los paquetes de Python, OVMS con el SHA-256 de su paquete y los dos modelos con el SHA-256 de sus pesos. Se regenera con `python generar_sbom.py` desde el entorno del agente. La revisión exacta de los modelos en Hugging Face no está fijada.

## Límites
- **No es un firewall:** el bloqueo de salida es un hook de auditoría de Python en el agente y en el MCP. No cubre a OVMS, a otros programas del equipo, a código nativo ni a un proxy local.
- **La API local no pide llave:** cualquier programa del equipo puede usar el modelo (R4).
- **Datos sin cifrar** en memoria, SQLite, `.eml` y bitácora. Solo se usan datos sintéticos; no uses datos reales de pacientes.
- **Un modelo de 4B se equivoca:** puede adivinar un ID real pero equivocado (lo cubre la aprobación humana, que muestra el nombre), preguntar en vez de actuar o redactar mal un correo. Las habilidades son instrucciones, no controles.
- **Mediciones pequeñas:** una corrida de los nueve casos y tres repeticiones de dos de ellos.
- **Solo CPU.** La GPU NVIDIA del equipo no se usa y no hay NPU.
- Los datos viven en memoria: al reiniciar se recarga la semilla (ADR-005).
