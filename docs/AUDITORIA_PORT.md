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
| `blood test` | 388/388 en verde |
| `blood check examples/*.blood` | OK (73 archivos) |
| Ejecución de humo de los 70 ejemplos | 70/70 OK; 69 `.xlsx`/`.xlsm` válidos con `zipfile.testzip()` y `gh491` rechaza fecha inválida |
| `python3 scripts/audit_port.py` | API C 289/289, utilidades 31/31, ejemplos 70/70, encapsulación OK, `deps: []` OK |

## 5. Benchmarks (`bench/run_compare.py`, 5000 × 10, 7 corridas intercaladas)

Medido con `libxlsxwriter` 1.2.5 `gcc -O3` frente a `bxlsxwriter`
`blood build --release --opt 3` en la máquina de auditoría tras la fase de
optimización:

| Modo | `const_memory` | C (ms) | Blood (ms) | C/Blood |
|---|---:|---:|---:|---:|
| `strings` | 0 | 88.57 | 17.20 | 5.15x |
| `strings` | 1 | 45.45 | 11.95 | 3.80x |
| `numbers` | 0 | 52.47 | 8.39 | 6.25x |
| `numbers` | 1 | 48.19 | 6.47 | 7.44x |
| `formulas` | 0 | 51.20 | 7.91 | 6.47x |
| `formulas` | 1 | 45.69 | 6.05 | 7.55x |
| `styles` | 0 | 65.63 | 9.31 | 7.05x |
| `styles` | 1 | 59.86 | 7.45 | 8.04x |
| `mixed` | 0 | 68.37 | 11.71 | 5.84x |
| `mixed` | 1 | 50.16 | 8.20 | 6.12x |

### Benchmarks de características (5000 × 10, mediana de 5 corridas intercaladas)

| Modo | `const_memory` | C (ms) | Blood (ms) | C/Blood |
|---|---:|---:|---:|---:|
| `images` | 0 | 4.34 | 3.17 | 1.37x |
| `images` | 1 | 4.39 | 3.06 | 1.44x |
| `comments` | 0 | 63.37 | 20.09 | 3.15x |
| `comments` | 1 | 58.19 | 15.59 | 3.73x |
| `urls` | 0 | 29.61 | 12.23 | 2.42x |
| `urls` | 1 | 25.82 | 9.53 | 2.71x |
| `rich` | 0 | 100.30 | 10.38 | 9.66x |
| `rich` | 1 | 110.58 | 10.48 | 10.55x |
| `conditional` | 0 | 30.71 | 24.46 | 1.26x |
| `conditional` | 1 | 28.83 | 20.12 | 1.43x |
| `validation` | 0 | 19.75 | 6.21 | 3.18x |
| `validation` | 1 | 17.95 | 4.00 | 4.49x |
| `tables` | 0 | 4.09 | 0.95 | 4.31x |
| `charts` | 0 | 15.98 | 3.48 | 4.60x |
| `charts` | 1 | 6.45 | 1.17 | 5.53x |

`tables` se ejecuta solo con `const_memory=0` porque las tablas no están
soportadas en ese modo en la API original. Los 15 `.xlsx` generados por estos
modos se validaron con `zipfile.testzip()`. Durante la ampliación se
detectaron y corrigieron dos problemas: el agrupado de formatos condicionales
por `sqref` era O(n²) y pasó a O(n) con `Map<str, u64>` (de 0.20x a 1.26x–1.43x
frente a C), y el contador de validaciones `u8` desbordaba a partir de 256
reglas (ahora `u32`, sin fallo con 5000 reglas).

Optimizaciones aplicadas en Fase 5 (sin cambiar la API ni la semántica OOXML):

- Núcleo: `sheets: Vec<WorksheetData>` directo (se eliminó `SheetRef` y el
  placeholder de extracción por celda), acceso mutable in-situ de hojas y de
  `sst` sin mover/ reconstruir la hoja en cada escritura.
- Fachada: los mensajes de error con interpolación (`"${row}, ${col}"`) solo se
  construyen en la rama de fallo; en el camino caliente no se asignan cadenas
  por celda.
- Celdas: `CellValue` compactado con `Box` para variantes voluminosas (fórmulas
  matriciales, hipervínculos y comentarios), reduciendo `CellData` de 184 B a
  ~72 B; rutas rápidas de inserción contigua al final de fila/celda; capacidad
  inicial de celdas por fila reservada para evitar reg crecimientos; validación
  de dimensiones sin comprobaciones duplicadas.
- Serialización XML: escritura directa de referencias `A1` con nombre de
  columna rápido (`col < 702`) y fila decimal precalculada por fila; atributos y
  celdas en `Bytes` sin asignaciones intermedias; buffer de hoja y
  `sharedStrings.xml` predimensionados; `constant_memory` escribe row a row
  directamente sobre `optimize_rows_xml`, resuelve marcadores in-situ sobre el
  buffer final (sin copia intermedia) y omite formatos repetidos consecutivos.
- Cadenas: `Sst` con arena contigua de bytes (una asignación total en lugar de
  una por cadena), tabla hash abierta por índices sin claves duplicadas y
  escritura XML de `sharedStrings.xml` en una sola pasada (control + XML);
  escapes y escaneos sobre slices `[u8]`; `push_dbl` escribe el `f64` formateado
  directamente en el buffer, con camino entero exacto y sin cadena intermedia.
- Empaquetado ZIP: CRC32 con `std.hash.crc32` (hardware/slicing-by-8), reserva de
  capacidad del buffer ZIP, `CompressScratch` reutilizado y deflate nivel 1 para
  entradas grandes (compromiso rendimiento/tamaño; el `.xlsx` resultante sigue
  siendo válido y compacto, ligeramente mayor en `mixed` y prácticamente igual
  en `strings`/`numbers`/`styles` respecto a C).
- Estilos: formatos usados deduplicados con `Set<u64>` en hojas normales y en
  `constant_memory`; marcador de estilo escrito directamente al buffer y
  resolución diferida sobre el buffer de salida final.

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
