#!/usr/bin/env bash
# Locates an already-downloaded Qwen2.5-1.5B-Instruct on this Mac (nothing is downloaded or modified).
set -u
echo "Searching for Qwen2.5-1.5B-Instruct..."
CANDIDATES=()
for root in "${HF_HUB_CACHE:-}" "${HF_HOME:-}/hub" "$HOME/.cache/huggingface/hub"; do
  [ -d "$root" ] || continue
  for d in "$root"/models--Qwen--Qwen2.5-1.5B-Instruct/snapshots/*/; do
    [ -f "${d}config.json" ] && CANDIDATES+=("${d%/}")
  done
done
# Folders that look like a model directory (config.json + safetensors) with "qwen" in the path
while IFS= read -r cfg; do
  dir="$(dirname "$cfg")"
  if ls "$dir"/*.safetensors >/dev/null 2>&1 && grep -qi '"Qwen2' "$cfg" 2>/dev/null; then CANDIDATES+=("$dir"); fi
done < <(find "$HOME" -maxdepth 6 -iname config.json -path '*[Qq]wen*' -not -path '*/node_modules/*' -not -path '*/Library/*' 2>/dev/null | head -50)
if [ ${#CANDIDATES[@]} -eq 0 ]; then
  echo "No local Qwen model found. Set QWEN_MODEL_PATH in backend/.env manually."; exit 1
fi
printf '%s\n' "${CANDIDATES[@]}" | sort -u | nl -w2 -s'. '
FIRST="$(printf '%s\n' "${CANDIDATES[@]}" | sort -u | head -1)"
echo
echo "Add this line to backend/.env:"
echo "QWEN_MODEL_PATH=$FIRST"
