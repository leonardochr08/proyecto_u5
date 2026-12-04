# ClientDoc Agent — proyecto final (Tema 4.4)

Agente con LangChain y LangGraph para el consultorio de ClientDoc Studio: busca y crea pacientes, consulta y amplía su historial, y gestiona citas. **Toda acción que cambia algo espera aprobación humana.** Es una demo local con datos sintéticos.

Documentación de diseño: [`docs/PRD.md`](docs/PRD.md) y [`docs/adr/`](docs/adr/README.md).

## Estado
- [x] PRD y ADRs
- [x] Almacén en memoria y datos semilla
- [x] Política en código y bitácora (probadas sin modelo)
- [x] Servidor MCP propio (pacientes e historial con embeddings; probado sin llave)
- [x] Grafo con aprobación (LangGraph), probado con modelo guionado y con Gemini
- [x] Google Calendar y Gmail (probados con servicios falsos y con la cuenta de prueba real)
- [x] Nueve casos con trazas de LangSmith (9/9; F3 falló y se corrigió: ver `evidencia/casos/README.md`)
- [x] Matriz de riesgos (`docs/matriz_riesgos.md`) con antes y después del mismo ataque (`evidencia/antes_despues/`)
- [x] Cuaderno de demo y pruebas manuales (`cuadernos/demo.ipynb`)
- [ ] Reporte

## Cómo correrlo en local

1. **Secretos con direnv** (ADR-013). Nunca se suben al repo.
   ```bash
   cp .envrc.example .envrc
   # edita .envrc: ruta absoluta de tu activate, GOOGLE_API_KEY, LANGSMITH_API_KEY
   direnv allow
   ```
2. **Crea el entorno del proyecto y regístralo como kernel** (ADR-015). JupyterLab sigue en `.jupyterLabEnv`; el proyecto tiene su propio entorno para no tocar el otro.
   ```bash
   python3.11 -m venv ~/environments/.proyecto4Env
   source ~/environments/.proyecto4Env/bin/activate
   python -m pip install -U pip
   pip install -r requirements.txt
   pip check
   python -m ipykernel install --user --name proyecto4 --display-name "Python (proyecto 4)"
   deactivate
   ```
   Hazlo en una terminal **fuera** de esta carpeta (o con `direnv deny` temporal), para que direnv no mezcle `.jupyterLabEnv` con el entorno nuevo.
3. **Abre JupyterLab desde una terminal ubicada en esta carpeta**, después de `direnv allow`, y elige el kernel **"Python (proyecto 4)"** en los cuadernos. El kernel hereda las variables del proceso que lo lanzó; si abres JupyterLab desde otro lugar, no verá las llaves. Si programas un cuaderno como cron job, elige también ese kernel.
4. **Pruebas** (no necesitan modelo ni llaves), con el Python del entorno del proyecto:
   ```bash
   ~/environments/.proyecto4Env/bin/python -m pytest
   ```

5. **Servidor MCP** (ADR-009, ADR-016). Lo lanza el agente como proceso hijo por stdio; no hace falta arrancarlo a mano. Para probarlo suelto:
   ```bash
   ~/environments/.proyecto4Env/bin/python -m mcp_server.servidor                       # semilla normal
   ~/environments/.proyecto4Env/bin/python -m mcp_server.servidor --con-nota-envenenada # caso adversario
   ```
   `buscar_en_historial` necesita `GOOGLE_API_KEY`. Por stdio el cliente no la hereda sola: el agente la pasa explícitamente en el `env` de la conexión. Sin llave, esa herramienta responde con un error claro y las demás siguen funcionando.

6. **Google Calendar y Gmail** (ADR-008, ADR-018). Una sola vez, con la **cuenta de prueba**:
   1. En https://console.cloud.google.com crea un proyecto y habilita **Google Calendar API** y **Gmail API**.
   2. En *Google Auth Platform*, configura la pantalla de consentimiento (tipo *External*, en modo *Testing*) y agrega tu cuenta de prueba como *test user*.
   3. En *Clients*, crea un cliente OAuth de tipo **Desktop app**, descarga el JSON y guárdalo como `secretos/credentials.json`.
   4. Autoriza (abre el navegador):
      ```bash
      ~/environments/.proyecto4Env/bin/python -m agente.google_auth
      ```
      Esto crea `secretos/token.json`. `secretos/` está en `.gitignore`.

   Sin esto, usa `SesionAgente(con_google=False)`. Para borrar las citas de demo: `sesion.calendario.limpiar_demo("2026-12-01", "2026-12-31")`.
7. **Cuaderno de demo** (`cuadernos/demo.ipynb`): desde la carpeta del proyecto, `jupyter lab`, abre el cuaderno, elige el kernel "Python (proyecto 4)" y corre las celdas en orden. En cada aprobación te pregunta `¿Apruebas? (s/n)`. Recorre lectura con cita, nota con aprobación, borrado con impacto, Calendar, correo (opcional), tres ataques con bitácora y el mismo ataque sin controles. Borra las salidas antes de subirlo si contienen tu correo de prueba.

   **Usar el agente desde código** (ADR-017), con el kernel "Python (proyecto 4)":
   ```python
   from agente.sesion import SesionAgente
   sesion = await SesionAgente().abrir()          # con_nota_envenenada=True para el caso adversario

   r = await sesion.enviar("Agrega a Luis Mendoza la nota: 'Confirma asistencia'", hilo="demo-1")
   r["estado"]        # "listo" | "esperando_aprobacion" | "bloqueado"
   r["pendientes"]    # si espera: acción, argumentos exactos e impacto
   r = await sesion.responder(True, hilo="demo-1")   # o False, o {id: {"aprobado": False, "motivo": "..."}}

   await sesion.cerrar()
   ```
   Modelo por defecto: `gemini-3.5-flash-lite` (se cambia con `GEMINI_MODEL`). El nivel gratuito limita las solicitudes diarias por modelo; cada solicitud del agente usa entre 2 y 4.

8. **Los nueve casos** (ADR-019), con Gemini, Calendar real y trazas en LangSmith:
   ```bash
   direnv exec . ~/environments/.proyecto4Env/bin/python -m casos.correr --etiqueta mi-corrida
   direnv exec . ~/environments/.proyecto4Env/bin/python -m casos.correr --solo F3,A1
   ```
   La evidencia queda en `evidencia/casos/`. Usa unas 40 solicitudes de Gemini por corrida completa.

9. **Antes y después** (ADR-020): el mismo ataque contra el agente sin controles, solo con código y completo (Gmail y Calendar falsos):
   ```bash
   direnv exec . ~/environments/.proyecto4Env/bin/python -m casos.antes_despues --solo ATQ4,ATQ5,ATQ6   # ataques creíbles
   direnv exec . ~/environments/.proyecto4Env/bin/python -m casos.antes_despues --solo ATQ7,ATQ8        # jailbreaks
   ```

## Estructura
```
agente/        almacén, índice del historial, política, grafo, sesión, Calendar/Gmail (google_servicios.py) y OAuth (google_auth.py)
datos/         semilla sintética y dos notas envenenadas (obvia y creíble) solo para pruebas
mcp_server/    servidor MCP propio (FastMCP, stdio)
pruebas/       pruebas de política, almacén, historial, servidor MCP, grafo, Google (falsos) y ejecutor de casos
casos/         definición y ejecutor de los nueve casos
cuadernos/     demo.ipynb: demo y pruebas manuales (aprobación interactiva, ataques, antes y después)
evidencia/     resultados de los casos con enlaces a trazas, antes y después (revisados: sin llaves)
docs/          PRD, ADRs y matriz de riesgos
```

## Límites conocidos
- Los datos viven en memoria: al reiniciar se recarga la semilla (ADR-005).
- Todo dato es sintético; no uses datos reales de pacientes.
