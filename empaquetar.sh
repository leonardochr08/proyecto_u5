#!/usr/bin/env bash
# Empaqueta lo que está en Git (HEAD), calcula su SHA-256 y lo prueba en una carpeta limpia.
# Uso: bash empaquetar.sh      (necesita internet para `pip install`; haz commit antes)
# Resultado: dist/<nombre>.zip y dist/<nombre>.zip.sha256
set -euo pipefail
cd "$(dirname "$0")"
ORIGEN="$PWD"
PY="${PYTHON:-python3.11}"

[ -z "$(git status --porcelain)" ] || { echo "Hay cambios sin commit. Haz commit y vuelve a correrlo."; git status --short; exit 1; }
NOMBRE="clientdoc-agente-local-u5-$(git rev-parse --short HEAD)"

echo "== 1. Paquete (solo archivos versionados)"
mkdir -p dist
git archive --format=zip --prefix="$NOMBRE/" -o "dist/$NOMBRE.zip" HEAD
( cd dist && sha256sum "$NOMBRE.zip" | tee "$NOMBRE.zip.sha256" )

echo "== 2. Verificar el hash y descomprimir en una carpeta limpia"
( cd dist && sha256sum -c "$NOMBRE.zip.sha256" )
LIMPIO="$(mktemp -d)"
unzip -q "dist/$NOMBRE.zip" -d "$LIMPIO"
cd "$LIMPIO/$NOMBRE"
echo "Carpeta limpia: $PWD"
echo "Contiene modelos, .env o bitácoras? (debe decir 0):"
find . \( -name "*.jsonl" -o -name ".env" -o -name ".envrc" -o -name "*.eml" -o -name "*.sqlite" -o -name "openvino_model.bin" \) | wc -l

echo "== 3. Entorno nuevo con requirements.txt"
"$PY" -m venv .venv
. .venv/bin/activate
python -m pip install -q -U pip
python -m pip install -q -r requirements.txt
python -m pip check

echo "== 4. Pruebas en la carpeta limpia"
python -m pytest -q

echo
echo "Listo: el paquete se instala y pasa las pruebas en una carpeta limpia."
echo "Para generar el SBOM desde ESTE entorno (sin paquetes sobrantes):"
echo "  $PWD/.venv/bin/python $PWD/generar_sbom.py --salida \"$ORIGEN/SBOM.cdx.json\""
