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

## 5. Benchmarks (`bench/run_compare.py`, 5000 × 10, 7 corridas intercaladas)

Medido con `libxlsxwriter` 1.2.5 `gcc -O3` frente a `bxlsxwriter`
`blood build --release --opt 3` en la máquina de auditoría tras la fase de
optimización:

| Modo | `const_memory` | C (ms) | Blood (ms) | C/Blood |
|---|---:|---:|---:|---:|
| `strings` | 0 | 110.89 | 38.14 | 2.91x |
| `strings` | 1 | 53.71 | 28.30 | 1.90x |
| `numbers` | 0 | 63.77 | 17.28 | 3.69x |
| `numbers` | 1 | 59.16 | 14.78 | 4.00x |
| `formulas` | 0 | 62.83 | 15.79 | 3.98x |
| `formulas` | 1 | 51.94 | 13.39 | 3.88x |
| `styles` | 0 | 77.67 | 18.25 | 4.26x |
| `styles` | 1 | 70.51 | 16.99 | 4.15x |
| `mixed` | 0 | 82.69 | 23.22 | 3.56x |
| `mixed` | 1 | 59.85 | 17.84 | 3.36x |

Optimizaciones aplicadas en Fase 5 (sin cambiar la API ni la semántica OOXML):

- Núcleo: `sheets: Vec<WorksheetData>` directo (se eliminó `SheetRef` y el
  placeholder de extracción por celda), acceso mutable in-situ de hojas y de
  `sst` sin mover/ reconstruir la hoja en cada escritura.
- Celdas: `CellValue` compactado con `Box` para variantes voluminosas (fórmulas
  matriciales, hipervínculos y comentarios), reduciendo `CellData` de 184 B a
  ~72 B; rutas rápidas de inserción contigua al final de fila/celda.
- Serialización XML: escritura directa de referencias `A1`, atributos y celdas
  en `Bytes` sin asignaciones intermedias; `constant_memory` escribe row a row
  directamente sobre `optimize_rows_xml` y resuelve marcadores solo cuando
  existen; `sharedStrings.xml` sin `Vec<XmlAttr>` por celda.
- Cadenas y validación: atajo de longitud (`len <= 32767` evita escanear UTF-16),
  camino ASCII rápido en `utf16_strlen`.
- Empaquetado ZIP: CRC32 con `std.hash.crc32` (hardware/slicing-by-8), reserva de
  capacidad del buffer ZIP, deflate nivel 4 con `CompressScratch` reutilizado
  (compromiso rendimiento/tamaño; los `.xlsx` siguen siendo más compactos que C
  en `strings`/`mixed`).
- Estilos: formatos usados deduplicados con `Set<u64>` en hojas normales y en
  `constant_memory`; marcador de estilo escrito directamente al buffer.

## 6. Riesgos y límites conocidos

- La comparación dorada de los 752 `.xlsx` funcionales de upstream no está
  automatizada en una suite única de CI; los módulos tienen pruebas unitarias
  y en el registro figuran los dorados validados por lote. Se recomienda añadir
  un runner automático de funcionales C→Blood en la siguiente fase.
- Los benchmarks son de una máquina concreta; usar `bench/run_compare.py` para
  reproducir y vigilar regresiones.
- `constant_memory` por filas en cadenas mantiene una copia propia por celda
  (`text.clone()`), necesaria para conservar la fila activa antes de volcarla;
  el coste ya está acotado y no compromete la ventaja frente a C.
