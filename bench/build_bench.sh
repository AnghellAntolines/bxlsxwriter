#!/usr/bin/env bash
# Compila los dos ejecutables de referencia (benchmark):
#   $WORK/libxlsxwriter_bench : C + libxlsxwriter original (Release -O3)
#   $WORK/bxlsxwriter_bench   : Blood + bxlsxwriter (release --opt 3)
# Uso: bash bench/build_bench.sh [DIR_TRABAJO]
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORK="${1:-/tmp/opencode/bxlsxwriter-bench}"
BLOOD="${BLOOD:-}"
if [[ -z "$BLOOD" ]]; then
  if command -v blood >/dev/null 2>&1; then BLOOD="$(command -v blood)"; else BLOOD="$HOME/.blood/bin/blood"; fi
fi

mkdir -p "$WORK"

echo "[1/4] Building upstream libxlsxwriter (Release -O3) in $WORK/lxw-build ..."
cmake -S "$ROOT/upstream/libxlsxwriter" -B "$WORK/lxw-build" \
  -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=OFF -DBUILD_TESTS=OFF -DBUILD_EXAMPLES=OFF >/dev/null
cmake --build "$WORK/lxw-build" -j"$(nproc)" >/dev/null

echo "[2/4] Building C/libxlsxwriter benchmark ..."
gcc -O3 -DNDEBUG \
  -I"$WORK/lxw-build/include" -I"$ROOT/upstream/libxlsxwriter/include" \
  "$ROOT/bench/libxlsxwriter_bench.c" "$WORK/lxw-build/libxlsxwriter.a" \
  -lz -lm -o "$WORK/libxlsxwriter_bench"

echo "[3/4] Staging bxlsxwriter sources for Blood build ..."
rm -rf "$WORK/stage"
mkdir -p "$WORK/stage"
cp "$ROOT/package.blood" "$ROOT/lib.blood" "$WORK/stage/"
if [[ -f "$ROOT/package.lock" ]]; then cp "$ROOT/package.lock" "$WORK/stage/"; fi
cp -r "$ROOT/src" "$WORK/stage/"
cp "$ROOT/bench/bxlsxwriter_bench_main.blood.in" "$WORK/stage/src/zz_bench_main.blood"

echo "[4/4] Building Blood/bxlsxwriter benchmark (release, --opt 3) ..."
(cd "$WORK/stage" && "$BLOOD" build bxlsxwriter.main --release --opt 3 -o "$WORK/bxlsxwriter_bench" >/dev/null)

echo "Built:"
ls -l "$WORK/libxlsxwriter_bench" "$WORK/bxlsxwriter_bench"
echo
echo "Examples:"
echo "  $WORK/libxlsxwriter_bench /tmp/out_libxlsxwriter.xlsx 5000 10 0 mixed"
echo "  $WORK/bxlsxwriter_bench   /tmp/out_bxlsxwriter.xlsx   5000 10 0 mixed"
echo "  python3 $ROOT/bench/run_compare.py $WORK 5000 10 7"
