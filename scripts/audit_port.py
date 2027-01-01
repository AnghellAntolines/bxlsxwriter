#!/usr/bin/env python3
"""Auditoría estática del portado `libxlsxwriter` → `bxlsxwriter`.

Comprueba encapsulación (`pub` solo en fachada), cero dependencias, cobertura de
nombres de la API pública C en el núcleo, utilidades, ejemplos traducidos y
ausencia de marcadores TODO/FIXME en `src/`.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
UP = ROOT / "upstream" / "libxlsxwriter"

# Nombres C cuyo equivalente en Blood es un alias semántico explícito.
CORE_ALIASES = {
    "workbook_close": "workbook_package + Workbook.save/to_bytes",
    "chartsheet_set_chart": "workbook_set_chartsheet_chart_opt",
    "chartsheet_set_chart_opt": "workbook_set_chartsheet_chart_opt",
    "worksheet_insert_chart": "worksheet_insert_chart_opt",
    "worksheet_insert_image": "worksheet_insert_image_buffer_opt",
    "worksheet_insert_image_opt": "worksheet_insert_image_buffer_opt",
}

UTILITY_ALIASES = {
    "lxw_col_to_name": "col_to_name",
    "lxw_datetime_to_excel_date_with_epoch": "datetime_to_excel_date_with_epoch",
    "lxw_datetime_to_excel_datetime": "datetime_to_excel_datetime",
    "lxw_datetime_validate": "datetime_validate",
    "lxw_hash_password": "hash_password",
    "lxw_name_to_col": "name_to_col",
    "lxw_name_to_col_2": "name_to_col_2",
    "lxw_name_to_row": "name_to_row",
    "lxw_name_to_row_2": "name_to_row_2",
    "lxw_quote_sheetname": "quote_sheetname",
    "lxw_rowcol_to_cell": "rowcol_to_cell",
    "lxw_rowcol_to_cell_abs": "rowcol_to_cell_abs",
    "lxw_rowcol_to_formula_abs": "rowcol_to_formula_abs",
    "lxw_rowcol_to_range": "rowcol_to_range",
    "lxw_rowcol_to_range_abs": "rowcol_to_range_abs",
    "lxw_str_is_empty": "str_is_empty",
    "lxw_str_tolower": "str_tolower",
    "lxw_strerror": "strerror",
    "lxw_unixtime_to_excel_date": "unixtime_to_excel_date",
    "lxw_unixtime_to_excel_date_with_epoch": "unixtime_to_excel_date_with_epoch",
    "lxw_utf16_strlen": "utf16_strlen",
    "lxw_utf8_strlen": "utf8_strlen",
    "lxw_version": "version",
    "lxw_version_id": "version_id",
    # Reemplazados por la std de Blood / memoria en vez de FFI o ficheros temporales.
    "lxw_fopen": "std.sys.Fs",
    "lxw_get_filehandle": "std.bytes.Bytes",
    "lxw_snprintf": "std.text.push_u64 / format_dbl",
    "lxw_sprintf_dbl": "format_dbl",
    "lxw_strdup": "str.clone",
    "lxw_strdup_formula": "strip_leading_equals + str.clone",
    "lxw_tmpfile": "std.bytes.Bytes",
}


def blood_defs() -> set[str]:
    names: set[str] = set()
    for f in SRC.glob("*.blood"):
        if f.name.endswith("_tests.blood"):
            continue
        text = f.read_text(encoding="utf-8")
        for m in re.finditer(r"^\s*(?:pub\s+|priv\s+)?fn\s+([A-Za-z0-9_]+)", text, re.M):
            names.add(m.group(1))
        for m in re.finditer(r"^\s*pub\s+fn\s+[A-Za-z0-9_]+\.([A-Za-z0-9_]+)", text, re.M):
            names.add("Facade." + m.group(1))
    return names


def header_public_api() -> set[str]:
    names: set[str] = set()
    for f in (UP / "include" / "xlsxwriter").glob("*.h"):
        s = f.read_text(encoding="utf-8")
        s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
        s = re.sub(r"//.*", "", s)
        for m in re.finditer(
            r"\b(workbook|worksheet|chartsheet|chart|format|chart_series|chart_axis|"
            r"chart_chartarea|chart_plotarea|chart_legend|chart_title)_([a-z0-9_]+)\s*\(",
            s,
        ):
            names.add(m.group(1) + "_" + m.group(2))
    return names


def utility_public_api() -> set[str]:
    s = (UP / "include" / "xlsxwriter" / "utility.h").read_text(encoding="utf-8")
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
    return set(re.findall(r"\b(lxw_[a-z0-9_]+)\s*\(", s))


def main() -> int:
    errors: list[str] = []

    pkg = (ROOT / "package.blood").read_text(encoding="utf-8")
    if "deps: []" not in pkg:
        errors.append("package.blood debe mantener deps: []")

    for f in sorted(SRC.glob("*.blood")):
        if f.name.startswith("facade") or f.name.endswith("_tests.blood"):
            continue
        text = f.read_text(encoding="utf-8")
        if re.search(r"^\s*pub\s+(fn|struct|enum|type|const)\b", text, re.M):
            errors.append(f"pub fuera de la fachada en {f.name}")

    defs = blood_defs()
    api = header_public_api()
    missing_api = sorted(x for x in api if x not in defs and x not in CORE_ALIASES)
    if missing_api:
        errors.append("API pública C sin implementación en Blood: " + ", ".join(missing_api))

    util = utility_public_api()
    missing_util = sorted(
        x for x in util if UTILITY_ALIASES.get(x, x[4:]) not in defs and x not in UTILITY_ALIASES
    )
    if missing_util:
        errors.append("Utilidades C sin portar: " + ", ".join(missing_util))

    upstream_examples = sorted(p.stem for p in (UP / "examples").glob("*.c"))
    missing_examples = [n for n in upstream_examples if not (ROOT / "examples" / f"{n}.blood").exists()]
    if missing_examples:
        errors.append("Ejemplos sin traducir: " + ", ".join(missing_examples))

    todo_hits = []
    for f in SRC.glob("*.blood"):
        if f.name.endswith("_tests.blood"):
            continue
        for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if "TODO" in line or "FIXME" in line:
                todo_hits.append(f"{f.name}:{i}")
    if todo_hits:
        errors.append("Marcadores TODO/FIXME en el núcleo: " + ", ".join(todo_hits))

    tests = sum(
        len(re.findall(r'^test "', f.read_text(encoding="utf-8"), re.M))
        for f in SRC.glob("*_tests.blood")
    )
    blood_examples = len(list((ROOT / "examples").glob("*.blood")))

    print("Auditoría bxlsxwriter")
    print(f"  API pública C cubierta: {len(api) - len(missing_api)}/{len(api)}")
    print(f"  Utilidades públicas C cubiertas: {len(util) - len(missing_util)}/{len(util)}")
    print(f"  Ejemplos upstream traducidos: {len(upstream_examples) - len(missing_examples)}/{len(upstream_examples)}"
          f" (archivos totales en examples/: {blood_examples})")
    print(f"  Pruebas Blood: {tests}")
    print("  Encapsulación `pub` solo en fachada: " + ("OK" if not any("pub fuera" in e for e in errors) else "FALLO"))
    print("  Cero dependencias: " + ("OK" if "deps: []" in pkg else "FALLO"))
    if errors:
        print("\nHallazgos:")
        for e in errors:
            print("  -", e)
        return 1
    print("\nResultado: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
