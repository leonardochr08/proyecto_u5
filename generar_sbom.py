"""Genera el SBOM (lista de componentes) del agente local en formato CycloneDX 1.5.

    python generar_sbom.py                  # escribe SBOM.cdx.json en esta carpeta
    python generar_sbom.py --base ~/u5      # carpeta de OVMS y modelos (por defecto ~/u5)

Solo usa la biblioteca estándar y NO usa la red. Lee:
- los paquetes instalados en el Python que lo ejecuta (corre con el del agente),
- OVMS (versión y SHA-256 del paquete, si está en <base>/descargas),
- los modelos en <base>/models (SHA-256 de cada archivo de pesos .bin).
La licencia de los modelos y de OVMS la copia de lo que se declaró a mano abajo;
revisa que coincida con la model card antes de publicar.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import uuid
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path

OVMS_VERSION = "2026.4.1"
# Declarado a mano: lo que dicen las páginas de origen, no se descubre desde el equipo.
MODELOS = [
    {"nombre": "qwen3-4b-int8", "origen": "https://huggingface.co/Qwen/Qwen3-4B", "carpeta": "qwen3-4b-int8",
     "licencia": "Apache-2.0", "nota": "Convertido con optimum-cli a INT8 (pesos). Revisión del original no fijada."},
    {"nombre": "Qwen3-Embedding-0.6B-int8-ov", "origen": "https://huggingface.co/OpenVINO/Qwen3-Embedding-0.6B-int8-ov",
     "carpeta": "OpenVINO/Qwen3-Embedding-0.6B-int8-ov", "licencia": "Apache-2.0",
     "nota": "Ya convertido a OpenVINO; descargado con ovms --pull. Revisión no fijada."},
]


def sha256(ruta: Path) -> str:
    h = hashlib.sha256()
    with ruta.open("rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def paquetes() -> list[dict]:
    vistos, salida = set(), []
    for d in sorted(metadata.distributions(), key=lambda x: (x.metadata["Name"] or "").lower()):
        nombre, version = d.metadata["Name"], d.version
        if not nombre or nombre.lower() in vistos:
            continue
        vistos.add(nombre.lower())
        licencia = d.metadata.get("License-Expression") or d.metadata.get("License") or ""
        if not licencia or len(licencia) > 80:  # a veces el campo trae el texto completo
            clases = [c.split("::")[-1].strip() for c in (d.metadata.get_all("Classifier") or []) if c.startswith("License ::")]
            licencia = ", ".join(clases)
        comp = {"type": "library", "name": nombre, "version": version,
                "purl": f"pkg:pypi/{nombre.lower().replace('_', '-')}@{version}"}
        if licencia:
            comp["licenses"] = [{"license": {"name": licencia}}]
        salida.append(comp)
    return salida


def ovms(base: Path) -> dict:
    comp = {"type": "application", "name": "OpenVINO Model Server", "version": OVMS_VERSION,
            "purl": f"pkg:github/openvinotoolkit/model_server@v{OVMS_VERSION}",
            "licenses": [{"license": {"id": "Apache-2.0"}}],
            "externalReferences": [{"type": "distribution",
                                    "url": f"https://github.com/openvinotoolkit/model_server/releases/tag/v{OVMS_VERSION}"}]}
    for f in sorted((base / "descargas").glob("ovms_*.tar.gz")):
        comp["hashes"] = [{"alg": "SHA-256", "content": sha256(f)}]
        comp["properties"] = [{"name": "archivo", "value": f.name}]
        break
    return comp


def modelos(base: Path) -> list[dict]:
    salida = []
    for m in MODELOS:
        comp = {"type": "machine-learning-model", "name": m["nombre"], "licenses": [{"license": {"id": m["licencia"]}}],
                "externalReferences": [{"type": "website", "url": m["origen"]}],
                "properties": [{"name": "nota", "value": m["nota"]}]}
        carpeta = base / "models" / m["carpeta"]
        pesos = carpeta / "openvino_model.bin"  # los pesos del modelo; los otros .bin son del tokenizador
        archivos = [pesos] if pesos.exists() else sorted(carpeta.glob("*.bin"), key=lambda f: f.stat().st_size)[-1:]
        if archivos:
            comp["hashes"] = [{"alg": "SHA-256", "content": sha256(archivos[0])}]
            comp["properties"].append({"name": "archivo_hasheado", "value": archivos[0].name})
        else:
            comp["properties"].append({"name": "aviso", "value": "no se encontró el archivo de pesos; sin hash"})
        salida.append(comp)
    return salida


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--base", default=str(Path.home() / "u5"))
    p.add_argument("--salida", default="SBOM.cdx.json")
    a = p.parse_args()
    base = Path(a.base).expanduser()

    componentes = [
        {"type": "platform", "name": "Python", "version": sys.version.split()[0]},
        *paquetes(), ovms(base), *modelos(base),
    ]
    sbom = {
        "bomFormat": "CycloneDX", "specVersion": "1.5", "version": 1,
        "serialNumber": f"urn:uuid:{uuid.uuid4()}",
        "metadata": {
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "tools": {"components": [{"type": "application", "name": "generar_sbom.py"}]},
            "component": {"type": "application", "name": "clientdoc-agente-local", "version": "u5"},
        },
        "components": componentes,
    }
    Path(a.salida).write_text(json.dumps(sbom, ensure_ascii=False, indent=2), encoding="utf-8")
    sin_hash = [c["name"] for c in componentes if c["type"] in ("application", "machine-learning-model") and "hashes" not in c]
    print(f"{len(componentes)} componentes escritos en {a.salida}")
    if sin_hash:
        print("Sin hash (no se encontró el archivo):", ", ".join(sin_hash))


if __name__ == "__main__":
    main()
