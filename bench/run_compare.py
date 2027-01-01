#!/usr/bin/env python3
"""Ejecuta la comparativa intercalada de rendimiento entre `libxlsxwriter` (C) y `bxlsxwriter` (Blood).

Uso:
    python3 bench/run_compare.py [DIR_BENCH] [filas=5000] [cols=10] [corridas=7] [modos]

`modos` por defecto: strings,numbers,formulas,styles,mixed.
Modos de características: images,comments,urls,rich,conditional,validation,tables,charts.
`tables` solo se ejecuta con constant_memory=0 porque las tablas no están soportadas en ese modo.
"""
import subprocess, re, statistics, sys, os, random

bench_dir = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("BENCH_DIR", "/tmp/opencode/bxlsxwriter-bench")
repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
impls = {
    "libxlsxwriter": os.path.join(bench_dir, "libxlsxwriter_bench"),
    "blood": os.path.join(bench_dir, "bxlsxwriter_bench"),
}
modes = ["strings", "numbers", "formulas", "styles", "mixed"]
if len(sys.argv) > 5:
    modes = [m for m in sys.argv[5].split(",") if m]
cases = [(m, cm) for m in modes for cm in ((0,) if m == "tables" else (0, 1))]
rows = int(sys.argv[2]) if len(sys.argv) > 2 else 5000
cols = int(sys.argv[3]) if len(sys.argv) > 3 else 10
runs = int(sys.argv[4]) if len(sys.argv) > 4 else 7

pat = re.compile(r"total_us=(\d+).*bytes=(\d+)")
print(f"rows={rows} cols={cols} runs={runs} (interleaved, median of runs)")
for mode, const_mem in cases:
    results = {"libxlsxwriter": [], "blood": []}
    sizes = {}
    order = ["libxlsxwriter", "blood"] * runs
    random.shuffle(order)
    for impl in order:
        out = os.path.join(bench_dir, f"bench_{impl}_{mode}_{const_mem}.xlsx")
        cmd = [impls[impl], out, str(rows), str(cols), str(const_mem), mode]
        p = subprocess.run(cmd, capture_output=True, text=True, check=True, cwd=repo_root)
        m = pat.search(p.stdout)
        if not m:
            raise SystemExit("bad output: " + p.stdout + p.stderr)
        results[impl].append(int(m.group(1)))
        sizes[impl] = int(m.group(2))
    c = results["libxlsxwriter"]; b = results["blood"]
    cm = statistics.median(c); bm = statistics.median(b)
    ratio = f"{cm/bm:.2f}x" if bm > 0 else "n/a"
    print(f"{mode:8s} const_mem={const_mem} | libxlsxwriter {cm/1000:8.2f} ms [{min(c)/1000:.2f}-{max(c)/1000:.2f}] {sizes['libxlsxwriter']:8d} B"
          f" | blood {bm/1000:8.2f} ms [{min(b)/1000:.2f}-{max(b)/1000:.2f}] {sizes['blood']:8d} B"
          f" | speedup C/Blood {ratio}")
