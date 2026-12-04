#!/usr/bin/env bash
# Descarga OVMS y los modelos, y convierte Qwen3-4B a INT4 e INT8.
# Todo queda en ~/u5 (fuera del repositorio). Requiere internet y ~20 GB libres.
set -euo pipefail

VER=2026.4.1
BASE="$HOME/u5"
ENTORNO="$HOME/environments/.convertirU5Env"
mkdir -p "$BASE/models" "$BASE/descargas"

. /etc/os-release
case "$VERSION_ID" in
  22.04) U=ubuntu22 ;;
  24.04) U=ubuntu24 ;;
  *) echo "Version no prevista: $VERSION_ID"; exit 1 ;;
esac

echo "== 1. OpenVINO Model Server $VER ($U)"
cd "$BASE/descargas"
F="ovms_${U}_${VER}_python_off.tar.gz"
URL="https://github.com/openvinotoolkit/model_server/releases/download/v$VER"
[ -f "$F" ] || { curl -fL -o "$F.parcial" "$URL/$F"; mv "$F.parcial" "$F"; }
curl -fL -o "$F.sha256" "$URL/$F.sha256"
ESPERADO=$(awk '{print $1}' "$F.sha256")
REAL=$(sha256sum "$F" | awk '{print $1}')
[ "$ESPERADO" = "$REAL" ] || { echo "El checksum no coincide: $F"; exit 1; }
echo "checksum correcto: $REAL"
tar -xzf "$F" -C "$BASE"

echo "== 2. Entorno de conversion (torch solo CPU)"
# torch necesita sys.get_int_max_str_digits; 3.11.0rc1 (Ubuntu 22.04) no lo trae.
PY=""
for C in python3.10 python3.11 python3.12; do
  if "$C" -c 'import sys, venv, ensurepip; sys.get_int_max_str_digits' 2>/dev/null; then PY="$C"; break; fi
done
[ -n "$PY" ] || { echo "Falta un Python compatible. Prueba: sudo apt install python3.10-venv"; exit 1; }
echo "Python elegido: $($PY --version)"
[ -d "$ENTORNO" ] || "$PY" -m venv "$ENTORNO"
. "$ENTORNO/bin/activate"
python -m pip install -U pip
# torch y torchvision deben venir del MISMO indice; si no cargan juntos, se reinstalan.
python -c 'import torch, torchvision' 2>/dev/null || python -m pip uninstall -y torch torchvision
python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
python -m pip install "optimum[openvino]" nncf
python -c 'import torch, torchvision; from transformers import PreTrainedModel; print("torch", torch.__version__, "| torchvision", torchvision.__version__)'
pip freeze > "$BASE/convertir-requirements.txt"

echo "== 3. Conversion de Qwen3-4B"
for P in int4 int8; do
  D="$BASE/models/qwen3-4b-$P"
  if [ ! -f "$D/openvino_model.bin" ]; then
    time optimum-cli export openvino --model Qwen/Qwen3-4B --weight-format "$P" "$D"
  fi
done
deactivate

echo "== 4. Modelo de embeddings"
LD_LIBRARY_PATH="$BASE/ovms/lib" "$BASE/ovms/bin/ovms" --pull \
  --model_repository_path "$BASE/models" \
  --source_model OpenVINO/Qwen3-Embedding-0.6B-int8-ov \
  --pooling LAST --task embeddings

echo "== 5. Tamanos (antes y despues)"
{
  du -shL "${HF_HOME:-$HOME/.cache/huggingface}/hub/models--Qwen--Qwen3-4B/snapshots"
  du -sh "$BASE"/models/qwen3-4b-*
} | tee "$BASE/tamanos.txt"
echo "Listo."
