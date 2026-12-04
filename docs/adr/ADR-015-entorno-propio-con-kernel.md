# ADR-015 — Entorno virtual propio del proyecto, registrado como kernel

- **Estado:** Aceptada (reemplaza a ADR-014)
- **Fecha:** 2026-12-01

## Contexto
ADR-014 instalaba las dependencias dentro de `.jupyterLabEnv`, protegiendo lo existente con un archivo de *constraints* y un `pip install --dry-run`. Ese entorno lo usan otros módulos del curso y además corre el JupyterLab del autor, con la extensión de tareas programadas (cron jobs) en la interfaz. Instalar ahí arriesga romper esos módulos o la propia interfaz, y obliga a convivir con límites ajenos al proyecto (por ejemplo, `google-cloud-aiplatform` limita `google-genai` a `<3.0.0`). Además, el pip de ese entorno (22.0.2) no tiene `--dry-run`.

## Decisión
- Se separa **dónde corre JupyterLab** de **dónde corre el cuaderno**:
  - JupyterLab y la extensión de cron jobs siguen en `.jupyterLabEnv`, sin cambios.
  - El proyecto tiene su propio entorno, `~/environments/.proyecto4Env` (Python 3.11), solo con lo de `requirements.txt` (que incluye `ipykernel`).
  - Ese entorno se registra como kernel ("Python (proyecto 4)") y los cuadernos del proyecto lo usan.
- Ya no se usan *constraints* ni `--dry-run`: no hay paquetes ajenos que proteger.
- `.envrc` sigue activando `.jupyterLabEnv`, porque desde ahí se lanza JupyterLab. Las llaves llegan igual (ADR-013).
- Tras instalar, se fijaron las versiones reales en `requirements.txt` (2026-12-01): `pip check` limpio y 28 pruebas pasando.

## Consecuencias
- `.jupyterLabEnv` queda intacto.
- El kernel hereda las variables del proceso de JupyterLab: sigue siendo obligatorio abrir JupyterLab desde la carpeta del proyecto con direnv activo.
- El servidor MCP se lanza desde el kernel, así que corre con el Python de `.proyecto4Env`, que es el que tiene `mcp`.
- Un cron job de un cuaderno del proyecto debe elegir el kernel "Python (proyecto 4)", y solo verá las llaves si JupyterLab se lanzó con direnv activo.
- `pytest` se corre con el Python de `.proyecto4Env`, no con el de `.jupyterLabEnv`.
- Las versiones fijadas caen dentro de los rangos de ADR-014. En un entorno aislado algunos topes ya no son necesarios (por ejemplo, `google-genai <3`); subirlos se documenta en un ADR nuevo.
