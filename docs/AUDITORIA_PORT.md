# Auditoría del portado `libxlsxwriter` v1.2.5 → `bxlsxwriter`

Fecha: 2027-01-01. Esta auditoría contrasta `upstream/libxlsxwriter` (26 archivos
`.c`, 34,552 líneas + cabeceras públicas) con el núcleo Blood privado
(`src/*.blood`), la fachada pública (`src/facade*.blood`), los benchmarks
(`bench/`) y los ejemplos (`examples/`).

## 1. Método

Se compararon automáticamente:

- Las **289 funciones públicas** declaradas en `include/xlsxwriter/*.h`
  (`workbook_*`, `worksheet_*`, `chartsheet_*`, `chart_*`, `format_*`,
  `chart_series_*`, `chart_axis_*`, `chart_chartarea_*`, `chart_plotarea_*`,
  `chart_legend_*`, `chart_title_*`).
- Las **31 utilidades públicas** de `include/xlsxwriter/utility.h`.
- Los **70 ejemplos** de `upstream/libxlsxwriter/examples/*.c` frente a
  `examples/*.blood`.
- Encapsulación (`pub` solo en `src/facade*.blood`), `deps: []` en
  `package.blood` y ausencia de `TODO`/`FIXME` en el núcleo.

El script reproducible es [`scripts/audit_port.py`](../scripts/audit_port.py).

## 2. Hallazgos iniciales

### Núcleo (`src/*.blood`)

- Los 26 módulos C están portados a Blood privado; no se encontraron `TODO`,
  `FIXME` ni funciones vacías.
- Las 289 funciones públicas C tienen equivalente en Blood. Solo 6 nombres usan
  alias semántico documentado:
  - `workbook_close` → `workbook_package` + `Workbook.save` / `Workbook.to_bytes`.
  - `chartsheet_set_chart[_opt]` → `workbook_set_chartsheet_chart_opt`.
  - `worksheet_insert_chart` → `worksheet_insert_chart_opt`.
  - `worksheet_insert_image[_opt]` → `worksheet_insert_image_buffer_opt`.
- Las 31 utilidades públicas C están portadas o sustituidas por `std`/memoria
  (`lxw_fopen`, `lxw_tmpfile`, `lxw_sprintf_dbl`, `lxw_strdup`, etc.).
- Los terceros C (`minizip`, `md5`, `tmpfileplus`, `queue.h`/`tree.h`) están
  reemplazados por `std.compress.deflate`/`src/zip_writer.blood`,
  `src/md5.blood`, `std.bytes.Bytes`, `Vec<T>`/`Map<K,V>`.

### Fachada pública (`src/facade*.blood`): brechas encontradas

Aunque el núcleo estaba implementado, buena parte de su API no era accesible
desde la fachada pública:

1. **Hojas (`facade_sheet.blood` / `facade.blood`)**: faltaban
   `activate`, `select`, `hide`, `set_first_sheet`, `repeat_columns`,
   `print_area` por coordenadas, `set_row`, `set_row_pixels[_opt]`,
   `set_column_pixels[_opt]`, `set_error_cell`, fórmulas matriciales y
   dinámicas (`write_array_formula[_num]`, `write_dynamic_array_formula[_num]`,
   `write_dynamic_formula[_num]` y variantes `_a1`), variantes `_a1` de
   booleanos, blancos, `unixtime`, fórmulas numéricas/texto y `write_url_opt`,
   alias `write_string[_a1]`, y opción ZIP64 del libro.
2. **Gráficos (`facade_chart.blood`)**: solo se exponían `title`, `style` y
   `series(categories/values/name)`. Estaban sin exponer las ~100 operaciones de
   `chart.c`: ejes completos (`chart_axis_*`), series (líneas, rellenos,
   patrones, marcadores, puntos, etiquetas simples/custom, tendencias, barras
   de error, suavizado), leyenda, título (fuente, diseño, overlay, rango),
   áreas de gráfico/trazado, tabla de datos, líneas de caída/máximo-mínimo,
   barras arriba/abajo, solapamiento, separación, rotación, hueco, celdas
   vacías/datos ocultos y opciones de inserción (`insert_chart_opt`).
3. **Formato/condicional**: `Color` no representaba el color no establecido
   (0), por lo que escalas de color y barras de datos por defecto de Excel no
   eran construibles desde la fachada. Se añadieron `Color.unset()`,
   `CondFormatSpec.color_scale_2_default()`,
   `CondFormatSpec.color_scale_3_default()` y
   `CondFormatSpec.data_bar_default()`.
4. **Utilidades**: las funciones públicas de `utility.h` (`rowcol_to_cell`,
   rangos, `quote_sheetname`, fechas seriales, `hash_password`, versión,
   longitudes UTF-8/16) no tenían fachada pública.
5. **Benchmarks**: `bench/bxlsxwriter_bench_main.blood.in` era un stub con
   `TODO` que no generaba archivos ni medía nada.
6. **Ejemplos**: solo existían 3 ejemplos propios; los 70 ejemplos oficiales de
   `libxlsxwriter` no tenían traducción a Blood.

## 3. Cambios realizados

- Nuevo `src/facade_worksheet.blood`: cubre todas las operaciones de hoja y
  libro anteriores, con validación de límites, variantes A1 y ZIP64.
- `src/facade_chart.blood` reescrito: expone especificaciones fluidas para
  línea, relleno, patrón, fuente, diseño, punto, etiqueta de datos, barras de
  error, ejes (`ChartAxisSpec`), series (`ChartSeriesSpec`), gráfico completo
  (`ChartSpec`), cuadrícula de tabla (`ChartTableGridSpec`) e inserción
  (`ChartInsertSpec`). Corrige además el título con fórmula (`=Hoja!$A$1`), que
  antes se guardaba como texto literal en la fachada.
- Nuevo `src/facade_util.blood`: utilidades públicas de coordenadas, rangos,
  fechas seriales, hash de contraseña, versión y textos.
- `src/facade_format.blood`: `Color.unset()`.
- `src/facade_table.blood`: constructores por defecto de escalas de color y
  barras de datos.
- `bench/bxlsxwriter_bench_main.blood.in`: implementa los 5 modos
  (`strings`, `numbers`, `formulas`, `styles`, `mixed`) y `constant_memory`
  con el mismo contrato de salida que el benchmark C.
- `examples/`: traducidos los **70/70** ejemplos oficiales (`.blood`), más los
  3 ejemplos previos; se añadieron activos de ejemplo en `examples/assets/`.
- Pruebas añadidas: `src/facade_worksheet_tests.blood`,
  `src/facade_util_tests.blood`, ampliación de `src/facade_chart_tests.blood`.
  Total: **386 pruebas Blood**.
- Script de auditoría repetible: `scripts/audit_port.py`.

## 4. Verificación

| Comprobación | Resultado |
|---|---|
| `blood check` | OK |
| `blood lint` | 0 hallazgos |
| `blood test` | 386/386 en verde |
| `blood check examples/*.blood` | OK (73 archivos) |
| Ejecución de humo de los 70 ejemplos | 70/70 OK; 69 `.xlsx`/`.xlsm` válidos con `zipfile.testzip()` y `gh491` rechaza fecha inválida |
| `python3 scripts/audit_port.py` | API C 289/289, utilidades 31/31, ejemplos 70/70, encapsulación OK, `deps: []` OK |

## 5. Benchmarks (`bench/run_compare.py`, 5000 × 10, 3 corridas intercaladas)

Medido con `libxlsxwriter` 1.2.5 `gcc -O3` frente a `bxlsxwriter`
`blood build --release --opt 3` en la máquina de auditoría:

| Modo | `const_memory` | C (ms) | Blood (ms) | C/Blood |
|---|---:|---:|---:|---:|
| `strings` | 0 | 97.18 | 82.76 | 1.17x |
| `strings` | 1 | 50.02 | 71.11 | 0.70x |
| `numbers` | 0 | 59.88 | 50.77 | 1.18x |
| `numbers` | 1 | 57.15 | 53.27 | 1.07x |
| `formulas` | 0 | 62.87 | 52.53 | 1.20x |
| `formulas` | 1 | 52.70 | 49.65 | 1.06x |
| `styles` | 0 | 71.57 | 51.67 | 1.39x |
| `styles` | 1 | 66.31 | 55.70 | 1.19x |
| `mixed` | 0 | 77.98 | 63.25 | 1.23x |
| `mixed` | 1 | 57.42 | 60.15 | 0.95x |

Punto pendiente de Fase 5 (rendimiento): `strings` con `constant_memory=1`
(71.11 ms frente a 50.02 ms en C) y `mixed` con `constant_memory=1` (0.95x).
El resto de modos ya supera a C en esta muestra.

## 6. Riesgos y límites conocidos

- La comparación dorada de los 752 `.xlsx` funcionales de upstream no está
  automatizada en una suite única de CI; los módulos tienen pruebas unitarias
  y en el registro figuran los dorados validados por lote. Se recomienda añadir
  un runner automático de funcionales C→Blood en la siguiente fase.
- Los benchmarks son de una máquina concreta; usar `bench/run_compare.py` para
  reproducir y vigilar regresiones.
- `constant_memory` por filas en cadenas aún asigna una cadena propia por celda
  (`text.clone()`); es el principal objetivo de optimización pendiente.
