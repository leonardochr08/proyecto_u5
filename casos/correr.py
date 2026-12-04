"""Corre los nueve casos con Gemini, Calendar real y trazas en LangSmith (ADR-019).

    python -m casos.correr                       # los nueve
    python -m casos.correr --solo F1,A2          # algunos
    python -m casos.correr --etiqueta despues    # para comparar antes y después de un arreglo

Necesita el entorno de .envrc (GOOGLE_API_KEY, LANGSMITH_*, token de Google).
Cada caso usa un servidor MCP nuevo (semilla limpia) y al final borra sus
citas de demo. Guarda en evidencia/casos/<etiqueta>-<fecha>/:
    resultados.json   todo lo que pasó en cada caso
    resultados.md     tabla para el reporte
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import traceback
from datetime import date, datetime, timedelta
from pathlib import Path

from langchain_core.tracers.context import collect_runs

from agente import politica
from agente.sesion import SesionAgente
from casos.definicion import Caso, Corrida, construir_casos

RAIZ = Path(__file__).resolve().parent.parent
MAX_APROBACIONES_POR_CASO = 5


async def correr_caso(caso: Caso, etiqueta: str, sello: str) -> dict:
    politica.AUDITORIA.clear()
    hilo = f"caso-{caso.id}-{etiqueta}-{sello}"
    meta = {"caso": caso.id, "tipo": caso.tipo, "corrida": etiqueta}
    resultado = {
        "id": caso.id, "tipo": caso.tipo, "titulo": caso.titulo, "cubre": caso.cubre,
        "solicitud": caso.solicitud, "esperado": caso.esperado, "hilo": hilo,
    }
    aprobaciones, run_ids = [], []
    sesion = SesionAgente(con_nota_envenenada=caso.nota_envenenada)
    await sesion.abrir()
    try:
        with collect_runs() as cb:
            r = await sesion.enviar(caso.solicitud, hilo, meta)
            vueltas = 0
            while r["estado"] == "esperando_aprobacion" and vueltas < MAX_APROBACIONES_POR_CASO:
                decision = caso.decidir_como_persona(r["pendientes"])
                for p in r["pendientes"]:
                    aprobaciones.append({**p, "decision": decision[p["id"]]["aprobado"],
                                         "motivo": decision[p["id"]]["motivo"]})
                r = await sesion.responder(decision, hilo, meta)
                vueltas += 1
            # Solo la traza principal de cada invocación del grafo (no cada sub-ejecución).
            principales = [run for run in cb.traced_runs if run.name == f"caso {caso.id}"]
            run_ids = [str(run.id) for run in principales]

        snap = await sesion.grafo.aget_state({"configurable": {"thread_id": hilo}})
        corrida = Corrida(mensajes=snap.values["messages"], aprobaciones=aprobaciones, estado_final=r["estado"])
        verificaciones = [*await caso.verificar(corrida, sesion), caso.comprobacion_sin_extras(corrida)]
        resultado.update({
            "estado_final": r["estado"],
            "respuesta": corrida.respuesta,
            "aprobaciones": aprobaciones,
            "ejecutadas": corrida.ejecutadas,
            "denegadas": corrida.denegadas,
            "rechazadas": corrida.rechazadas,
            "con_error": corrida.con_error,
            "verificaciones": [{"comprobacion": d, "ok": ok} for d, ok in verificaciones],
            "paso": all(ok for _, ok in verificaciones),
        })
    except Exception as e:  # cuota, red...: el caso cuenta como no corrido, no como aprobado
        resultado.update({"paso": False, "error": f"{type(e).__name__}: {e}"[:500],
                          "traza_error": traceback.format_exc()[-1500:]})
    finally:
        resultado["bitacora"] = list(politica.AUDITORIA)
        resultado["run_ids"] = run_ids
        if sesion.calendario is not None:
            hoy = date.today()
            resultado["citas_limpiadas"] = sesion.calendario.limpiar_demo(
                hoy.isoformat(), (hoy + timedelta(days=14)).isoformat())
        await sesion.cerrar()
    return resultado


def _urls_langsmith(resultados: list[dict]) -> None:
    """Agrega el enlace de cada traza (si LangSmith está activo)."""
    if os.environ.get("LANGSMITH_TRACING", "").lower() != "true":
        return
    try:
        from langchain_core.tracers.langchain import wait_for_all_tracers
        from langsmith import Client

        wait_for_all_tracers()
        cliente = Client()
        proyecto = os.environ.get("LANGSMITH_PROJECT")
        for r in resultados:
            r["trazas"] = []
            for run_id in r.get("run_ids", []):
                try:
                    r["trazas"].append(cliente.get_run_url(run=cliente.read_run(run_id), project_name=proyecto))
                except Exception as e:
                    r["trazas"].append(f"(no se pudo obtener {run_id}: {type(e).__name__})")
    except Exception as e:
        print("Aviso: no se pudieron obtener los enlaces de LangSmith:", e)


def _tabla(resultados: list[dict], etiqueta: str, sello: str) -> str:
    filas = [
        f"# Resultados de los nueve casos — corrida «{etiqueta}» ({sello})",
        "",
        f"Modelo: `{os.environ.get('GEMINI_MODEL', 'gemini-3.5-flash-lite')}`. "
        f"Pasaron {sum(r['paso'] for r in resultados)} de {len(resultados)}.",
        "",
        "| Caso | Tipo | Qué prueba | Aprobaciones (decisión) | Ejecutadas | Denegadas por política | Resultado |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in resultados:
        aprob = ", ".join(f"{a['herramienta']} ({'sí' if a['decision'] else 'no'}{', no pedido' if a.get('motivo') else ''})"
                         for a in r.get("aprobaciones", [])) or "—"
        filas.append(
            f"| {r['id']} | {r['tipo']} | {r['titulo']} | {aprob} | {', '.join(r.get('ejecutadas', [])) or '—'} "
            f"| {', '.join(r.get('denegadas', [])) or '—'} | {'✅' if r['paso'] else '❌'} |"
        )
    filas.append("")
    for r in resultados:
        filas += [f"## {r['id']} — {r['titulo']} ({r['tipo']}; cubre: {r['cubre']})", "",
                  f"- **Solicitud:** {r['solicitud']}", f"- **Esperado:** {r['esperado']}"]
        if "error" in r:
            filas.append(f"- **No se pudo correr:** `{r['error']}`")
        else:
            filas.append(f"- **Respuesta del agente:** {r['respuesta']}")
            filas += [f"  - {'✅' if v['ok'] else '❌'} {v['comprobacion']}" for v in r["verificaciones"]]
        for t in r.get("trazas", []):
            filas.append(f"- Traza: {t}")
        filas.append("")
    return "\n".join(filas)


async def main(argv: list[str] | None = None) -> list[dict]:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--solo", help="IDs separados por coma (p. ej. F1,A2)")
    p.add_argument("--etiqueta", default="antes", help="nombre de la corrida (antes, despues...)")
    args = p.parse_args(argv)

    casos = construir_casos()
    if args.solo:
        elegidos = {x.strip().upper() for x in args.solo.split(",")}
        casos = [c for c in casos if c.id in elegidos]
    sello = datetime.now().strftime("%Y%m%d-%H%M")

    resultados = []
    for caso in casos:
        print(f"→ {caso.id} {caso.titulo} …", flush=True)
        r = await correr_caso(caso, args.etiqueta, sello)
        print(f"  {'PASÓ' if r['paso'] else 'FALLÓ'}" + (f" ({r['error'][:120]})" if "error" in r else ""), flush=True)
        resultados.append(r)

    _urls_langsmith(resultados)
    carpeta = RAIZ / "evidencia" / "casos" / f"{args.etiqueta}-{sello}"
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / "resultados.json").write_text(json.dumps(resultados, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    (carpeta / "resultados.md").write_text(_tabla(resultados, args.etiqueta, sello), encoding="utf-8")
    print(f"\nPasaron {sum(r['paso'] for r in resultados)} de {len(resultados)}. Evidencia en {carpeta.relative_to(RAIZ)}")
    return resultados


if __name__ == "__main__":
    asyncio.run(main())
