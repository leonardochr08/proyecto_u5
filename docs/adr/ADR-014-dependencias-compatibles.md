# ADR-014 — Dependencias compatibles con el entorno existente

- **Estado:** Reemplazada por ADR-015 (entorno propio con kernel). Los hallazgos de versiones siguen siendo la base de los rangos de `requirements.txt`.
- **Fecha:** 2026-12-01

## Contexto
El entorno `.jupyterLabEnv` (Python 3.11.0rc1) ya trae muchos paquetes de otros módulos del curso, entre ellos `mcp 1.28.0`, `google-genai 2.14.0`, `google-cloud-aiplatform 1.162.0`, `pydantic 2.12.5`, `httpx 0.28.1`, `tenacity 9.1.3` y `websockets 16.0`. Instalar sin cuidado podría romper esos módulos.

## Hallazgos (a partir de los metadatos publicados de cada paquete)
- `langchain-google-genai` 4.5.x exige `google-genai >=3.3.0`. Esa versión choca con `google-cloud-aiplatform`, que limita `google-genai` a `<3.0.0` (en su última versión; la instalada, 1.162.0, convive hoy con google-genai 2.14.0).
- `langchain-google-genai` 4.4.0 exige `google-genai >=2.20.0,<3.0.0` (según el registro de un resolvedor público). Con eso basta subir `google-genai` dentro de la serie 2.x.
- `langchain-mcp-adapters` 0.3.x exige `mcp >=1.24.0,<2.0.0`: el `mcp 1.28.0` instalado sirve; **no se debe subir a 2.x**.
- `langgraph` 1.2.x y `langchain-core` 1.8.x aceptan `pydantic 2.12.5`, `tenacity 9.1.3`, `xxhash` y `packaging 26.2` ya instalados. `langchain-core` puede pedir un `certifi` más nuevo.
- Se agregan paquetes nuevos sin conflicto previsto: `langsmith`, `langchain-core`, `langgraph-*`, `httpx2`, `requests-toolbelt`, `uuid-utils`, `zstandard`, `jsonpatch`.
- El paquete `langchain` no se usa: el grafo se escribe con `langgraph` y `langchain-core`. Se omite para reducir superficie de conflicto.
- El entorno trae pip 22.0.2, que no tiene `--dry-run` (llegó en pip 22.2). Hay que actualizar pip antes del ensayo; es la única excepción a "no usar `-U`".
- Python 3.11.0rc1: varios paquetes piden `>=3.11`; pip evalúa `sys.version_info[:3]`, es decir 3.11.0, y debería aceptarlo.

## Decisión
- Rangos acotados en `requirements.txt` (ver ese archivo).
- Antes de instalar se genera un archivo de *constraints* con el `pip freeze` actual, **excepto** `google-genai` y `certifi`, que deben poder moverse. Se prueba con `pip install --dry-run`.
- Si el resolvedor falla, el plan B es un entorno virtual propio del proyecto, solo con estas dependencias.
- Tras instalar, se fijan las versiones reales con `pip freeze` filtrado.

## Consecuencias
- No se actualiza `google-cloud-aiplatform` ni nada fuera de lo listado.
- Si el profesor o el curso exigen una versión distinta, se documenta como cambio en un ADR nuevo.
- Limitación: esta verificación se hizo leyendo metadatos publicados, sin instalar. La prueba real es el `--dry-run` del autor.
