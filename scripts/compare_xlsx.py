#!/usr/bin/env python3
"""Comparador componente a componente de archivos .xlsx para bxlsxwriter.

Replica la lógica de comparación de ``upstream/libxlsxwriter/test/functional/helper_functions.py``
usando únicamente la biblioteca estándar de Python 3.
"""

from __future__ import annotations

import argparse
import difflib
import os.path
import re
import sys
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple
from zipfile import BadZipFile, LargeZipFile, ZipFile

BINARY_EXTENSIONS = frozenset({".png", ".jpeg", ".gif", ".bmp", ".wmf", ".emf", ".bin"})


def _xml_to_list(xml_str: str) -> List[str]:
    """Convierte una cadena XML en una lista de elementos para comparación."""
    stripped = xml_str.strip()
    if not stripped:
        return []

    parser = re.compile(r">\s*<")
    elements = [s.replace("\r", "") for s in parser.split(stripped)]

    for index, element in enumerate(elements):
        if not element:
            continue
        if not element.startswith("<"):
            element = "<" + element
        if not element.endswith(">"):
            element = element + ">"
        elements[index] = element

    return elements


def _vml_to_list(vml_str: str) -> List[str]:
    """Convierte una cadena VML generada por Excel en una lista comparable."""
    vml_str = vml_str.replace("\r", "")
    lines = vml_str.split("\n")
    normalized = ""

    for line in lines:
        if not line:
            continue

        line = line.strip()
        line = line.replace("'", '"')

        if re.search(r'"$', line):
            line += " "

        if re.search(r">$", line):
            line += "\n"

        line = line.replace("><", ">\n<")

        if line == "<x:Anchor>\n":
            line = line.strip()

        normalized += line

    normalized = normalized.rstrip()
    return normalized.split("\n") if normalized else []


def _sort_rel_file_data(xml_elements: List[str]) -> List[str]:
    """Reordena los elementos internos de archivos de relaciones y [Content_Types].xml."""
    if len(xml_elements) <= 2:
        return list(xml_elements)

    elements = list(xml_elements)
    first = elements.pop(0)
    last = elements.pop()
    elements.sort()
    elements.insert(0, first)
    elements.append(last)
    return elements


def _indent_elements(xml_elements: Sequence[str]) -> List[str]:
    """Indenta los elementos XML para facilitar la lectura de diferencias."""
    indent_level = 0
    indented_elements: List[str] = []

    for element in xml_elements:
        if element.startswith("</"):
            indent_level = max(0, indent_level - 1)

        indented_elements.append("    " * indent_level + element)

        if (
            not element.startswith("</")
            and "</" not in element
            and not element.endswith("/>")
        ):
            indent_level += 1

    return indented_elements


def _normalize_ignore_elements(
    ignore_elements: Optional[Dict[str, Sequence[str]] | Iterable[str]],
) -> Dict[str, List[str]]:
    """Normaliza la estructura de elementos ignorados a ``{archivo: [regex, ...]}``."""
    normalized: Dict[str, List[str]] = {}
    if not ignore_elements:
        return normalized

    if isinstance(ignore_elements, dict):
        for filename, patterns in ignore_elements.items():
            normalized[filename] = list(patterns)
        return normalized

    for spec in ignore_elements:
        filename, sep, pattern = spec.partition("=")
        if not sep or not filename or not pattern:
            raise ValueError(
                f"Formato inválido para ignore_element '{spec}'; se esperaba ARCHIVO=REGEX"
            )
        normalized.setdefault(filename, []).append(pattern)

    return normalized


def _format_file_list_diff(got_files: List[str], exp_files: List[str]) -> str:
    """Genera un resumen legible cuando difieren los miembros del contenedor ZIP."""
    got_set = set(got_files)
    exp_set = set(exp_files)
    missing = sorted(exp_set - got_set)
    extra = sorted(got_set - exp_set)

    lines = ["Los archivos internos del contenedor ZIP no coinciden:"]
    if missing:
        lines.append("  Faltan en GOT:")
        lines.extend(f"    - {name}" for name in missing)
    if extra:
        lines.append("  Sobran en GOT:")
        lines.extend(f"    + {name}" for name in extra)
    if not missing and not extra:
        lines.append(f"  GOT: {got_files}")
        lines.append(f"  EXP: {exp_files}")
    return "\n".join(lines)


def _format_xml_diff(filename: str, got_xml: List[str], exp_xml: List[str]) -> str:
    """Genera un diff unificado legible entre dos listas de elementos XML indentados."""
    diff_lines = list(
        difflib.unified_diff(
            exp_xml,
            got_xml,
            fromfile=f"exp/{filename}",
            tofile=f"got/{filename}",
            lineterm="",
            n=3,
        )
    )
    if not diff_lines:
        return f"Diferencia en {filename}"
    return f"Diferencia en {filename}:\n" + "\n".join(diff_lines)


def _normalize_xml_strings(
    filename: str, got_xml_str: str, exp_xml_str: str
) -> Tuple[str, str]:
    """Aplica las normalizaciones de helper_functions.py según el archivo OOXML."""
    if filename == "docProps/core.xml":
        exp_xml_str = re.sub(r" ?John", "", exp_xml_str)
        exp_xml_str = re.sub(
            r"\d\d\d\d-\d\d-\d\dT\d\d:\d\d:\d\dZ", "", exp_xml_str
        )
        got_xml_str = re.sub(
            r"\d\d\d\d-\d\d-\d\dT\d\d:\d\d:\d\dZ", "", got_xml_str
        )

    if filename == "xl/workbook.xml":
        exp_xml_str = re.sub(r"<workbookView[^>]*>", "<workbookView/>", exp_xml_str)
        got_xml_str = re.sub(r"<workbookView[^>]*>", "<workbookView/>", got_xml_str)
        exp_xml_str = re.sub(r"<calcPr[^>]*>", "<calcPr/>", exp_xml_str)
        got_xml_str = re.sub(r"<calcPr[^>]*>", "<calcPr/>", got_xml_str)

    if re.match(r"xl/worksheets/sheet\d+\.xml$", filename):
        exp_xml_str = re.sub(r'horizontalDpi="200" ', "", exp_xml_str)
        exp_xml_str = re.sub(r'verticalDpi="200" ', "", exp_xml_str)
        exp_xml_str = re.sub(r'(<pageSetup[^>]*) r:id="rId1"', r"\1", exp_xml_str)

    if re.match(r"xl/charts/chart\d+\.xml$", filename):
        exp_xml_str = re.sub(r"<c:pageMargins[^>]*>", "<c:pageMargins/>", exp_xml_str)
        got_xml_str = re.sub(r"<c:pageMargins[^>]*>", "<c:pageMargins/>", got_xml_str)

    return got_xml_str, exp_xml_str


def compare_xlsx_files(
    got: str | os.PathLike[str],
    exp: str | os.PathLike[str],
    ignore_files: Optional[Iterable[str]] = None,
    ignore_elements: Optional[Dict[str, Sequence[str]] | Iterable[str]] = None,
) -> Tuple[bool, str]:
    """Compara dos archivos .xlsx componente a componente.

    Devuelve ``(True, "Ok")`` si son equivalentes según las reglas de
    ``helper_functions.py`` o ``(False, detalle)`` en caso contrario.
    """
    ignored_file_set = set(ignore_files or ())
    ignored_elem_map = _normalize_ignore_elements(ignore_elements)

    try:
        got_zip_ctx = ZipFile(got, "r")
    except (OSError, BadZipFile, LargeZipFile) as exc:
        return False, f"Error al abrir archivo GOT '{got}': {exc}"

    try:
        exp_zip_ctx = ZipFile(exp, "r")
    except (OSError, BadZipFile, LargeZipFile) as exc:
        got_zip_ctx.close()
        return False, f"Error al abrir archivo EXP '{exp}': {exc}"

    with got_zip_ctx as got_zip, exp_zip_ctx as exp_zip:
        got_files = sorted(
            name for name in got_zip.namelist() if name not in ignored_file_set
        )
        exp_files = sorted(
            name for name in exp_zip.namelist() if name not in ignored_file_set
        )

        if got_files != exp_files:
            return False, _format_file_list_diff(got_files, exp_files)

        for filename in exp_files:
            got_bytes = got_zip.read(filename)
            exp_bytes = exp_zip.read(filename)

            extension = os.path.splitext(filename)[1].lower()
            if extension in BINARY_EXTENSIONS:
                if got_bytes != exp_bytes:
                    return (
                        False,
                        f"Diferencia binaria en {filename} "
                        f"(got: {len(got_bytes)} bytes, exp: {len(exp_bytes)} bytes)",
                    )
                continue

            got_xml_str = got_bytes.decode("utf-8")
            exp_xml_str = exp_bytes.decode("utf-8")

            if "<<" in got_xml_str:
                return False, f"Doble etiqueta de apertura '<<' en {filename}"

            if got_xml_str == exp_xml_str:
                continue

            got_xml_str, exp_xml_str = _normalize_xml_strings(
                filename, got_xml_str, exp_xml_str
            )

            if re.search(r"\.vml$", filename):
                got_xml = _xml_to_list(got_xml_str)
                exp_xml = _vml_to_list(exp_xml_str)
            else:
                got_xml = _xml_to_list(got_xml_str)
                exp_xml = _xml_to_list(exp_xml_str)

            if filename in ignored_elem_map:
                for pattern in ignored_elem_map[filename]:
                    exp_xml = [tag for tag in exp_xml if not re.match(pattern, tag)]
                    got_xml = [tag for tag in got_xml if not re.match(pattern, tag)]

            if filename == "[Content_Types].xml" or re.search(r"\.rels$", filename):
                got_xml = _sort_rel_file_data(got_xml)
                exp_xml = _sort_rel_file_data(exp_xml)

            got_xml = _indent_elements(got_xml)
            exp_xml = _indent_elements(exp_xml)

            if got_xml != exp_xml:
                return False, _format_xml_diff(filename, got_xml, exp_xml)

    return True, "Ok"


def _run_self_test() -> int:
    """Ejecuta auto-pruebas usando archivos reales de upstream sin modificarlos."""
    repo_root = Path(__file__).resolve().parent.parent
    xlsx_dir = repo_root / "upstream" / "libxlsxwriter" / "test" / "functional" / "xlsx_files"

    sample_a = xlsx_dir / "autofilter00.xlsx"
    sample_b = xlsx_dir / "autofilter01.xlsx"
    sample_chart = xlsx_dir / "chart_area01.xlsx"

    for path in (sample_a, sample_b, sample_chart):
        if not path.is_file():
            print(f"[FAIL] No se encontró el archivo de prueba: {path}", file=sys.stderr)
            return 1

    checks: List[Tuple[str, bool, str]] = []

    ok_same, detail_same = compare_xlsx_files(sample_a, sample_a)
    checks.append(("Mismo archivo (autofilter00.xlsx)", ok_same and detail_same == "Ok", detail_same))

    ok_chart, detail_chart = compare_xlsx_files(sample_chart, sample_chart)
    checks.append(("Mismo archivo con gráfico (chart_area01.xlsx)", ok_chart and detail_chart == "Ok", detail_chart))

    ok_diff, detail_diff = compare_xlsx_files(sample_a, sample_b)
    checks.append(
        (
            "Archivos distintos (autofilter00 vs autofilter01)",
            (not ok_diff) and bool(detail_diff),
            detail_diff.splitlines()[0] if detail_diff else "",
        )
    )

    xml_list = _xml_to_list("<a>  <b/></a>")
    checks.append(("Conversión _xml_to_list", xml_list == ["<a>", "<b/>", "</a>"], str(xml_list)))

    sorted_rels = _sort_rel_file_data(["<Types>", "<z/>", "<a/>", "</Types>"])
    checks.append(
        (
            "Ordenación _sort_rel_file_data",
            sorted_rels == ["<Types>", "<a/>", "<z/>", "</Types>"],
            str(sorted_rels),
        )
    )

    all_passed = True
    for name, passed, info in checks:
        status = "PASS" if passed else "FAIL"
        print(f"[{status}] {name}: {info}")
        if not passed:
            all_passed = False

    return 0 if all_passed else 1


def _parse_ignore_element(value: str) -> Tuple[str, str]:
    """Valida y divide un argumento ``ARCHIVO=REGEX``."""
    filename, sep, pattern = value.partition("=")
    if not sep or not filename or not pattern:
        raise argparse.ArgumentTypeError(
            f"Formato inválido '{value}'; debe ser ARCHIVO=REGEX"
        )
    return filename, pattern


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Punto de entrada CLI."""
    parser = argparse.ArgumentParser(
        description="Compara dos archivos .xlsx componente a componente."
    )
    parser.add_argument("got", nargs="?", metavar="GOT", help="Archivo .xlsx generado")
    parser.add_argument("exp", nargs="?", metavar="EXP", help="Archivo .xlsx esperado")
    parser.add_argument(
        "--ignore-file",
        action="append",
        default=[],
        metavar="NOMBRE",
        help="Archivo interno del ZIP a ignorar (repetible).",
    )
    parser.add_argument(
        "--ignore-element",
        action="append",
        default=[],
        type=_parse_ignore_element,
        metavar="ARCHIVO=REGEX",
        help="Elemento XML a ignorar en ARCHIVO según REGEX (repetible).",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Ejecuta auto-pruebas internas con archivos de upstream.",
    )

    args = parser.parse_args(argv)

    if args.self_test:
        return _run_self_test()

    if not args.got or not args.exp:
        parser.error("Se requieren los argumentos GOT y EXP (o --self-test).")

    ignore_elements: Dict[str, List[str]] = {}
    for filename, pattern in args.ignore_element:
        ignore_elements.setdefault(filename, []).append(pattern)

    equal, detail = compare_xlsx_files(
        args.got,
        args.exp,
        ignore_files=args.ignore_file,
        ignore_elements=ignore_elements,
    )

    if equal:
        print(detail)
        return 0

    print(detail, file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
