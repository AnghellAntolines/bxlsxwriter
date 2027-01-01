#!/usr/bin/env bash
# Descarga el código fuente de libxlsxwriter v1.2.5 en `upstream/libxlsxwriter`
# (requerido únicamente para referencia del portado y la comparativa de rendimiento
# en `bench/`; no hace falta para usar `bxlsxwriter` como librería).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEST="$ROOT/upstream/libxlsxwriter"

if [[ -d "$DEST/.git" ]] || [[ -f "$DEST/License.txt" ]]; then
  echo "upstream/libxlsxwriter ya existe en $DEST"
  exit 0
fi

mkdir -p "$ROOT/upstream"
git clone --depth 1 --branch v1.2.5 https://github.com/jmcnamara/libxlsxwriter.git "$DEST"
echo "Listo: libxlsxwriter v1.2.5 clonado en $DEST"
