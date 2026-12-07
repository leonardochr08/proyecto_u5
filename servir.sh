#!/usr/bin/env bash
# Levanta OVMS en 127.0.0.1:8000 con el LLM y los embeddings.
# Uso: bash servir.sh [int8|int4]     (Ctrl+C para detener)
set -euo pipefail
P="${1:-int8}"
BASE="$HOME/u5"
M="$BASE/models"
OVMS="$BASE/ovms/bin/ovms"
export LD_LIBRARY_PATH="$BASE/ovms/lib"
LLM="qwen3-4b-$P"
CFG="$M/config_$P.json"

"$OVMS" --configure --model_path "$M/$LLM" --task text_generation \
  --target_device CPU --cache_size 2 --tool_parser hermes3 --reasoning_parser qwen3
# Los embeddings tambien se fijan en CPU; sin esto OVMS elige la GPU por su cuenta.
"$OVMS" --configure --model_path "$M/OpenVINO/Qwen3-Embedding-0.6B-int8-ov" \
  --task embeddings --target_device CPU --pooling LAST
rm -f "$CFG"
"$OVMS" --add_to_config --config_path "$CFG" --model_name "$LLM" --model_path "$M/$LLM"
"$OVMS" --add_to_config --config_path "$CFG" --model_name qwen3-embedding \
  --model_path "$M/OpenVINO/Qwen3-Embedding-0.6B-int8-ov"

exec "$OVMS" --config_path "$CFG" --rest_port 8000 \
  --rest_bind_address 127.0.0.1 --grpc_bind_address 127.0.0.1 \
  --allowed_origins http://127.0.0.1:8000
