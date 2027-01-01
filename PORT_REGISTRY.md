# Registro de Portado (`libxlsxwriter` v1.2.5 → `bxlsxwriter`)

Este documento es el registro oficial 1:1 del portado de `upstream/libxlsxwriter` (`v1.2.5`, 26 archivos C / 34,552 líneas + cabeceras) a Blood puro (`bxlsxwriter`).

> Estrategia de ejecución en lotes cortos para IAs pequeñas (esfuerzo medio): consulta [PLAN_MIGRACION.md](PLAN_MIGRACION.md).

## Leyenda de estado

- `[ ] Pendiente` — aún no portado.
- `[~] En progreso` — implementación parcial o en pruebas.
- `[x] Portado` — lógica completa, `blood check && blood lint && blood test` en verde.
- `[★] Optimizado` — portado + validado en `bench/run_compare.py` superando a C.

---

## Resumen por fases

| Fase | Objetivo | Módulos | Estado |
|---|---|---|---|
| **Fase 0** | Estructura, `upstream`, medidores (`bench/`), fachada mínima y smoke tests | `package.blood`, `lib.blood`, `bench/*`, `facade.blood` | `[x] Completada` |
| **Fase 1** | Base OOXML: tipos, utilidades, hash, XML writer, ZIP/Deflate packager, shared strings | `common`, `utility`, `hash_table`, `xmlwriter`, `packager`, `shared_strings` | `[x] Completada` |
| **Fase 2** | Núcleo de libro y hojas: formatos, estilos, tema, relaciones, content types, core/app/custom, workbook, worksheet | `format`, `styles`, `theme`, `relationships`, `content_types`, `core`, `app`, `custom`, `workbook`, `worksheet` | `[x] Completada` |
| **Fase 3** | Elementos enriquecidos: tablas, dibujos, comentarios, VML, gráficos y hojas de gráfico, metadata, rich values | `table`, `drawing`, `comment`, `vml`, `chart`, `chartsheet`, `metadata`, `rich_value*` | `[~] En progreso` |
| **Fase 4** | Fachada amigable completa (`src/facade*.blood`), ejemplos y benchmarks superando a C | `facade*.blood`, `examples/*`, `bench/*` | `[~] En progreso` |

---

## Inventario completo de módulos (`upstream/libxlsxwriter/src/`)

Total de código fuente C en `upstream/libxlsxwriter/src/`: **34,552 líneas** en **26 archivos `.c`** (+ `include/xlsxwriter/common.h` y utilidades de terceros).

### Fase 1 — Infraestructura, XML y empaquetado ZIP

| Archivo C (`upstream`) | Líneas C | Módulo destino (`src/`) | Responsabilidad principal | Estado | Notas de rendimiento en Blood |
|---|---:|---|---|---|---|
| `include/xlsxwriter/common.h` | — | `src/types.blood`, `src/error.blood`, `src/consts.blood` | Enums, códigos de error `lxw_error`, constantes OOXML | `[x] Portado` | Lote F0-01: enums nativos, ids opacos `Copy`, límites refinados de fila/columna y mapeo `LxwErrorCode`→`XlsxError`; contratos en `docs/CONTRATOS_NUCLEO.md` |
| `src/utility.c` | 814 | `src/utility.blood`, `src/utility_date.blood` | Coordenadas A1 (`lxw_rowcol_to_cell`), fechas Excel, rutas, helpers UTF-8 | `[x] Portado` | F0-02: coordenadas, rangos, UTF-8/UTF-16, comillas de hoja y `strerror`; F0-03: fechas Excel 1900/1904, unixtime, versión y `hash_password`. Pruebas en `utility_tests.blood` y `utility_date_tests.blood` |
| `src/hash_table.c` | 224 | reemplazo directo con `std.Map` | Tabla hash interna (o reemplazo directo con `Map<K, V>`) | `[x] Portado` | F0-07: se descarta portar la tabla hash C; el núcleo usa `Map<K,V>`/`Set<K>` de `std` (decisión documentada en `docs/CONTRATOS_NUCLEO.md`) |
| `src/xmlwriter.c` | 449 | `src/xmlwriter.blood` | Escritor XML en streaming, escape de atributos y texto | `[x] Portado` | Lote F0-05: `XmlWriter` sobre `Bytes` con `XmlAttr`, escape de atributos/datos/control/URL y formato `%.16G`; pruebas en `xmlwriter_tests.blood` |
| `src/packager.c` | 2,271 | `src/zip_writer.blood`, `src/package_ooxml.blood` | Generación de archivo `.xlsx` (ZIP32/ZIP64, CRC32, Deflate) | `[~] En progreso` | F0-06a/b: ZIP en memoria validado con `zipfile`. F2-15a: empaquetado OOXML básico (libro, hojas, estilos, tema, shared strings, rels, app/core/custom) validado contra dorados `simple01`, `simple02` y `simple03` con `scripts/compare_xlsx.py`. Pendiente elementos de Fase 3 |
| `src/shared_strings.c` | 279 | `src/shared_strings.blood` | Tabla de cadenas compartidas (`sst`) y deduplicación | `[x] Portado` | F0-08: `Vec<SstElement>` en orden de inserción + `Map<str,u64>`; XML exacto con `xml:space=preserve`, control chars y rich strings; pruebas en `shared_strings_tests.blood` |

### Fase 2 — Libro, hojas, estilos y metadatos base

| Archivo C (`upstream`) | Líneas C | Módulo destino (`src/`) | Responsabilidad principal | Estado | Notas de rendimiento en Blood |
|---|---:|---|---|---|---|
| `src/format.c` | 832 | `src/format.blood` | Propiedades de formato de celda (fuente, borde, relleno, alineación, número) | `[x] Portado` | F1-01/F1-02: `Format`, claves font/border/fill y todos los setters con validaciones; accessors xf/dxf sin hash C; pruebas en `format_tests.blood` |
| `src/styles.c` | 1,454 | `src/styles.blood` | Generación de `xl/styles.xml` (`fonts`, `fills`, `borders`, `cellXfs`, `dxfs`) | `[x] Portado` | F1-03/F1-04a: `Styles` con `Vec<Format>`, fuentes/rellenos/bordes/xf/alineación/protección/dxfs/tableStyles y ensamblado completo; pruebas exactas de upstream en `styles_tests.blood` |
| `src/theme.c` | 349 | `src/theme.blood` | Generación de `xl/theme/theme1.xml` | `[x] Portado` | F1-04b: XML exacto de 6995 bytes verificado por SHA-256 contra `theme.c`; pruebas en `theme_tests.blood` |
| `src/relationships.c` | 269 | `src/relationships.blood` | Archivos `.rels` de paquete, workbook y hojas | `[x] Portado` | F1-05a: `Relationships` con `Vec<RelTuple>`, rId secuencial y rich values; pruebas en `relationships_tests.blood` |
| `src/content_types.c` | 413 | `src/content_types.blood` | `[Content_Types].xml` | `[x] Portado` | F1-05b: `ContentTypes` con `Vec` de defaults/overrides y helpers de partes; pruebas en `content_types_tests.blood` |
| `src/core.c` | 294 | `src/core.blood` | `docProps/core.xml` (título, autor, fechas) | `[x] Portado` | F1-05c: `DocProperties`/`Core`, XML exacto con namespaces y fechas ISO; pruebas en `core_xml_tests.blood` |
| `src/app.c` | 447 | `src/app.blood` | `docProps/app.xml` (propiedades de aplicación y hojas) | `[x] Portado` | F1-05d: `App` con `HeadingPairs`/`TitlesOfParts`/Company/HyperlinkBase; pruebas exactas en `app_tests.blood` |
| `src/custom.c` | 225 | `src/custom.blood` | `docProps/custom.xml` (propiedades personalizadas) | `[x] Portado` | F1-05e: `Custom` con `Vec<CustomProperty>`, tipos string/double/int/bool/datetime y pid desde 2; pruebas en `custom_tests.blood` |
| `src/workbook.c` | 2,913 | `src/workbook*.blood` | Gestión de libro, hojas, nombres definidos, caché de formatos | `[~] En progreso` | F2-01/F2-02/F2-03: modelo de libro, hojas, validación de nombres, formatos y deduplicación, nombres definidos, propiedades/custom, XML completo. Pendiente prepare_drawings/vml/tables y VBA (Fase 3) |
| `src/worksheet.c` | 11,837 | `src/worksheet*.blood` | Celdas, filas, columnas, rangos combinados, validación, autofiltro, formato condicional, imágenes, impresión | `[~] En progreso` | Portados modelo, celdas/fórmulas/URL/comentarios, botones VML (`button01..05/08..12/15`), fondo y cabecera/pie con imágenes VML (`header_image01..20/22/55`, `background01..08`), imágenes embebidas en celdas y fallback de error (`embed_image01..14`), `constant_memory` real por streaming (`optimize01/02/04/05/06/08/13/14/21..26`), cadenas enriquecidas (`rich_string01..12`, `escapes03`), layout, vista/protección, tablas (`table01`), comentarios/VML (`comment01`), autofiltro/filtros, validación (`data_validation01`), formato condicional (`cond_format01`), metadata dinámica (`dynamic_array01`), imágenes (`image01`/`image02`) y gráficos/chartsheets (`chart_column01`/`chart_line01`/`chart_pie01`/`chartsheet01`). Pendientes comentarios avanzados y `ignore_errors` |

### Fase 3 — Tablas, dibujos, comentarios, VML, gráficos y rich values

| Archivo C (`upstream`) | Líneas C | Módulo destino (`src/`) | Responsabilidad principal | Estado | Notas de rendimiento en Blood |
|---|---:|---|---|---|---|
| `src/table.c` | 305 | `src/table.blood`, `src/worksheet_table.blood` | Tablas de Excel (`xl/tables/table*.xml`) | `[x] Portado` | F3-01/F3-02/F3-03: modelo, XML, integración en hoja (`worksheet_add_table`, celdas de encabezado/totales/fórmulas, `tableParts`), preparación de libro y empaquetado; validado dorado `table01` con `scripts/compare_xlsx.py` |
| `src/drawing.c` | 967 | `src/drawing.blood`, `src/worksheet_image.blood`, `src/workbook_drawings.blood` | Dibujos e imágenes (`xl/drawings/drawing*.xml`) | `[x] Portado` | F3-04/F3-05/F3-06: modelo de dibujo y XML, parseo PNG/JPEG/BMP/GIF, MD5, posicionamiento EMUs, empaquetado de media/drawings/rels y fachada de imágenes; validados dorados `image01` y `image02` |
| `src/comment.c` | 444 | `src/comment.blood`, `src/worksheet_comment.blood` | Comentarios de celda (`xl/comments*.xml`) | `[x] Portado` | F3-07/F3-10: modelo, XML, integración hoja/VML/paquete y relaciones, `CommentOptions` completas (tamaño, escala, offsets, celda inicial, visibilidad, color, fuente y autor) y fachada `CommentSpec`; pruebas en `comment_tests.blood`, `worksheet_comment_tests.blood` y `worksheet_comment_options_tests.blood`; validados dorados `comment01..10` |
| `src/vml.c` | 1,063 | `src/vml.blood`, `src/worksheet_comment.blood` | VML heredado para comentarios y botones (`xl/drawings/vmlDrawing*.vml`) | `[x] Portado` | F3-08/F3-09/F3-10: modelo VML completo, XML de botones/comentarios/imágenes, posicionamiento/anchors, empaquetado y relaciones; pruebas en `vml_tests.blood` y `worksheet_comment_tests.blood`; validado dorado `comment01` |
| `src/chart.c` | 7,051 | `src/chart_model.blood`, `src/chart_series.blood`, `src/chart_axes.blood`, `src/chart_xml.blood`, `src/worksheet_chart.blood` | Gráficos (barras, líneas, área, pastel, dispersión, radar, ejes, series, leyendas) | `[x] Portado` | Modelo, API de series/ejes, XML completo (puntos `c:dPt`, data labels simples/custom, trendlines completas, error bars X/Y, fuentes/ejes, línea por defecto de scatter, leyendas), cachés de etiquetas custom, dibujos/paquete y fachada `ChartSpec`. Validados dorados `chart_column01`, `chart_line01`, `chart_pie01`, `chart_data_labels01/21/28/29`, `chart_errorbars01/02`, `chart_points01/02`, `chart_scatter01`, `chart_area01/doughnut01/radar01`, `chart_axis02` y `chart_font01` |
| `src/chartsheet.c` | 519 | `src/chartsheet.blood`, `src/worksheet_chart.blood` | Hojas dedicadas de gráfico (`xl/chartsheets/sheet*.xml`) | `[x] Portado` | Modelo con `WorksheetData` embebido, API de activación/selección/ocultar/proteger/página/gráfico, XML, dibujos absolutos, empaquetado, relaciones y fachada; validado dorado `chartsheet01` |
| `src/metadata.c` | 439 | `src/metadata.blood` | `xl/metadata.xml` (arreglos dinámicos y rich values) | `[x] Portado` | F3-20a/F3-21: XML exacto, pruebas y empaquetado en `package_ooxml` (metadata dinámica validada con `dynamic_array01`) |
| `src/rich_value.c` | 191 | `src/rich_value.blood` | `xl/richData/rdrichvalue.xml` | `[x] Portado` | Flujo completo de imágenes embebidas (duplicados, decorativas, descripciones) integrado con `metadata.xml`, `rdrichvalue.xml`, `richValueRel.xml`, `rdrichvaluestructure.xml`, `rdRichValueTypes.xml` y `richValueRel.xml.rels`; validados dorados `embed_image01..14` |
| `src/rich_value_rel.c` | 142 | `src/rich_value_parts.blood` | `xl/richData/richValueRel.xml` | `[x] Portado` | F3-20b: XML exacto y pruebas en `rich_value_parts_tests.blood` |
| `src/rich_value_structure.c` | 162 | `src/rich_value_parts.blood` | `xl/richData/rdrichvaluestructure.xml` | `[x] Portado` | F3-20b: XML exacto y pruebas en `rich_value_parts_tests.blood` |
| `src/rich_value_types.c` | 199 | `src/rich_value_parts.blood` | `xl/richData/rdpropertybag*.xml` | `[x] Portado` | F3-20b: XML exacto y pruebas en `rich_value_parts_tests.blood` |

### Terceros en `upstream/libxlsxwriter/third_party/` (reemplazados por `std`)

| Componente C (`upstream`) | Reemplazo en `bxlsxwriter` | Estado | Notas |
|---|---|---|---|
| `minizip/` (`zip.c`, `ioapi.c`) | Implementación ZIP pura sobre `std.compress.deflate` + `std.bytes.Bytes` | `[ ] Pendiente` | Sin archivos temporales ni FFI zlib |
| `md5/` (`md5.c`) | Hash MD5 puro en `src/utility.blood` (para hashes de protección/hoja) | `[ ] Pendiente` | Puro Blood |
| `tmpfileplus/` | Buffers en memoria `std.bytes.Bytes` (o streaming directo a `std.sys.Fs`) | `[ ] Pendiente` | Evita I/O temporal en disco |
| `queue.h` / `tree.h` | `Vec<T>`, `Map<K, V>`, índices `u64` | `[ ] Pendiente` | Mayor localidad de caché que punteros C |

---

## Fase 4 — Fachada pública amigable (`src/facade*.blood`)

| Módulo (`src/`) | Superficie pública prevista | Estado |
|---|---|---|
| `src/facade.blood` | `Workbook`, `Worksheet`, `XlsxError`, `SheetId`, `FormatId`, `save_to_file`, `to_bytes` | `[~] Básica funcional` |
| `src/facade_format.blood` | `FormatSpec`, `Color`, `Align`, `BorderStyle`, `Pattern` | `[x] Portado` |
| `src/facade_chart.blood` | `ChartSpec`, `ChartSeries`, `ChartAxis`, `ChartId` | `[ ] Pendiente` |
| `src/facade_table.blood` | `TableSpec`, `TableColumn`, `ValidationSpec`, `CondFormatSpec` | `[ ] Pendiente` |
| `src/facade_tests.blood` | Suite de pruebas públicas y verificación de encapsulación (`priv` del núcleo) | `[~] Esqueleto` |

---

## Registro de cambios del portado

- **2027-01-01 — VBA**: Portados `workbook_add_vba_project`, `workbook_add_signed_vba_project`, `workbook_set_vba_name` y `worksheet_set_vba_name`, nombres clave VBA por defecto en cierre, content types/relaciones macroEnabled, `xl/vbaProject.bin`, `xl/vbaProjectSignature.bin`, `xl/_rels/vbaProject.bin.rels` y fachada `add_vba_project[_bytes]`, `add_signed_vba_project[_bytes]`, `set_vba_name` y `set_worksheet_vba_name`. Pruebas en `src/workbook_vba_tests.blood`; validados dorados `button07/13/14` y `macro01..04`. 349 pruebas en verde.
- **2027-01-01 — Comentarios completos**: Portadas `CommentOptions` completas y su aplicación en `_get_comment_params`/`comment_obj_with_options` (ancho, alto, escalas, offsets, fila/columna inicial, visibilidad, color, fuente, familia y autor), `worksheet_write_comment_opt` con opciones y fachada `CommentSpec`/`Workbook.write_comment_spec[_a1]`. Pruebas en `src/worksheet_comment_options_tests.blood`; validados dorados `comment01..10`. 345 pruebas en verde.
- **2027-01-01 — Botones VML**: Portados `_get_button_params`, `worksheet_insert_button[_opt]` y `button_objs` en la hoja, empaquetado VML de botones/comentarios y fachada `ButtonSpec`/`Workbook.insert_button[_a1]`. Pruebas en `src/worksheet_button_tests.blood`; validados dorados `button01..05/08..12/15`. 340 pruebas en verde.
- **2027-01-01 — Fondo, cabecera y pie con imágenes**: Portados `worksheet_set_header_opt`/`footer_opt` con `&G`/`&[Picture]`, `_worksheet_set_header_footer_image`, `worksheet_set_background[_buffer]`, preparación de imágenes de cabecera/pie y fondo en `workbook_prepare_drawings`, objetos VML y relaciones de cabecera en `workbook_prepare_vml`/`package_ooxml`, y fachada `HeaderFooterSpec`/`Workbook.set_header[_opt]`/`set_footer[_opt]`/`set_background[_buffer]`. Pruebas en `src/worksheet_header_tests.blood`; validados dorados `header_image01..20/22/55` y `background01..08`. 336 pruebas en verde.
- **2027-01-01 — Imágenes embebidas y rich values**: Portados `worksheet_embed_image[_opt]`, `worksheet_embed_image_buffer[_opt]`, `worksheet_set_error_cell`, modelo real de `embedded_image_props` (descripción, decorativa, duplicados MD5, formato, URL), deduplicación y asignación de ids en `workbook_prepare_drawings`, `xl/media` con embebidas primero, `xl/richData/_rels/richValueRel.xml.rels` con extensiones reales y celdas `t="e" vm` con `#VALUE!`. Fachada `embed_image[_a1]`, `embed_image_buffer[_a1]` y `ImageSpec.cell_format`. Pruebas en `src/worksheet_embed_image_tests.blood`; validados dorados `embed_image01..14`. 344 pruebas en verde.
- **2027-01-01 — `constant_memory` real (streaming por filas)**: Implementado `optimize_row` con volcado y liberación de filas al avanzar (`worksheet_optimize_advance`, `worksheet_flush_optimize_row`, `worksheet_optimize_finalize`), serialización optimizada sin `spans` con resolución diferida de estilos por marcador, `worksheet_find_cell` sobre la fila activa, rechazo de escrituras a filas pasadas y soporte en `worksheet_set_row_opt`; `package_ooxml` finaliza y recolecta formatos en orden de uso. Pruebas en `src/worksheet_optimize_tests.blood`; validados dorados `optimize01/02/04/05/06/08/13/14/21..26`. 339 pruebas en verde.
- **2027-01-01 — Cadenas enriquecidas (`rich strings`)**: Portado `worksheet_write_rich_string` a `src/worksheet_write_cells.blood` con validación de fragmentos, generación de `<r><rPr>...</rPr><t>...</t></r>` usando `styles_write_rich_font`/`styles_write_string_fragment`, modo SST (`is_rich = true`) y modo optimizado (`InlineRichString` con escapado de controles). Añadida fachada pública `RichString`, `RichStringPart` y `Workbook.write_rich_string[_a1]` en `src/facade_rich.blood`. Pruebas en `src/worksheet_rich_string_tests.blood` y `src/facade_rich_tests.blood`; validados dorados `rich_string01..12` y `escapes03`. 322 pruebas en verde.
- **2027-01-01 — Gráficos avanzados (F3-15/F3-16/F3-17)**: Completados en `chart_xml.blood` los writers de puntos por serie (`c:dPt`), etiquetas de datos personalizadas (`c:dLbl/c:dLbls`, formato, posición, separador, leyenda, porcentaje, leader lines), líneas de tendencia (todos los tipos, periodo/orden, forecast, intercepto, ecuación, R², nombre y línea), barras de error X/Y, fuente/ejes exactos y línea por defecto de dispersión; añadido el poblado de cachés de etiquetas custom en `worksheet_chart.blood`. Nuevas pruebas en `src/chart_xml_tests.blood`; validados dorados `chart_data_labels01/21/28/29`, `chart_errorbars01/02`, `chart_points01/02`, `chart_scatter01`, `chart_area01/doughnut01/radar01`, `chart_axis02`, `chart_font01` y `chart_format11/26`. 317 pruebas en verde.
- **2027-01-01**: Creación inicial de `bxlsxwriter`, clonado de `upstream/libxlsxwriter` `v1.2.5` (34,552 líneas C), estructura de carpetas, documentación (`AGENTS.md`, `README.md`, `CONTRIBUTING.md`, `PORT_REGISTRY.md`) y medidores comparativos (`bench/`).
- **2027-01-01**: Se añade `PLAN_MIGRACION.md` con la cola de lotes cortos (F0–F5), reglas de tamaño para IAs pequeñas, contratos congelados, arquitectura destino de archivos y diseño de la fachada amigable. Sin cambios de código todavía.
- **2027-01-01 — Chartsheet y fachada de propiedades**: Portado `chartsheet.c` completo e integrado en dibujos/paquete/relaciones/fachada; validado dorado `chartsheet01`. Añadida fachada `DocumentProperties` y `Workbook.set_properties`. 308 pruebas en verde. Gráficos validados contra dorados `chart_column01`, `chart_line01`, `chart_pie01` (comparación XML exacta) y `chartsheet01`.
- **2027-01-01 — F3-11..F3-18 (gráficos)**: Portados modelo de gráficos, API de series/ejes, writers XML de tipos básicos, preparación de cachés/dibujos, empaquetado de charts/drawings y fachada `ChartSpec`/`ChartSeriesSpec`; validado dorado `chart_column01`. 306 pruebas en verde.
- **2027-01-01 — F3-06/Imágenes**: Portado `drawing.c` completo e integración end-to-end de imágenes (PNG/JPEG/BMP/GIF, deduplicación MD5, posicionamiento, `xl/media`, `xl/drawings`, rels, content types y fachada). Validados dorados `image01` e `image02`; 287 pruebas en verde.
- **2027-01-01 — F3-11 (avance)**: Implementados autofiltro/filtros por columna, validación de datos completa, formato condicional (reglas y extensions 2010), integración de metadata/rich values en el paquete y fachada pública de tablas/validación/condicional/autofiltro/comentarios. Validados dorados `data_validation01`, `cond_format01`, `dynamic_array01`; 278 pruebas en verde.
- **2027-01-01 — F3-10 y cierre de sesión**: Integración end-to-end de comentarios/VML, validada contra dorado `comment01`; ejemplo compilable `examples/ventas.blood`; limpieza de `__pycache__`; 276 pruebas Blood en verde. Pendiente principal de Fase 3: dibujos/imágenes, validación de datos, formato condicional completo, filtros de autofiltro y gráficos/chartsheet; pendiente Fase 4: fachada de tablas/comentarios/gráficos, ejemplos y benchmarks.
- **2027-01-01 — F3-03**: Integración end-to-end de tablas en hoja y paquete OOXML; prueba dorada REAL `table01` coincide con upstream. 272 pruebas en verde.
- **2027-01-01 — F3-09/F3-20b**: Completado VML (ensamblado y writers restantes) y portados `rich_value_rel`, `rich_value_structure`, `rich_value_types`; 267 pruebas en verde.
- **2027-01-01 — Fase 3 (parcial)**: Portados `table.c`, `comment.c`, `metadata.c`, `rich_value.c` y primera mitad de `vml.c`; auditados los archivos dejados por los agentes interrumpidos (correcciones de sintaxis/ownership en `comment.blood`/`table.blood`, lint limpio). 254 pruebas en verde.
- **2027-01-01 — Fase 4 (fachada básica)**: F4-01 y F4-02: `Workbook` real sobre `WorkbookData`, IDs públicos movidos a fachada, `FormatSpec`/`Color`/`Align`/`BorderStyle`/`Pattern`, escritura de celdas/fórmulas/URLs, layout/vista, `to_bytes` y `save` a disco. 233 pruebas en verde y `pub` solo en `src/facade*.blood`. Pendientes fachada de tablas/validación/condicional/gráficos y ejemplos (F4-05..F4-08).
- **2027-01-01 — Fase 2 (núcleo funcional)**: Portados modelo de hoja/libro, escritura de celdas, fórmulas, fechas, URLs, comentarios básicos, columnas/filas/merge, vista/página/protección, nombres definidos, formatos/estilos, XML de libro y hoja y empaquetado OOXML básico. Validación dorada REAL: `simple01`, `simple02` y `simple03` coinciden con los `.xlsx` de upstream vía `scripts/compare_xlsx.py`. 221 pruebas Blood en verde. Funcionalidades enriquecidas quedan para Fase 3.
- **2027-01-01 — Fase 1 (F1-01..F1-06)**: Portados completos `format.c`, `styles.c`, `theme.c`, `relationships.c`, `content_types.c`, `core.c`, `app.c` y `custom.c` con pruebas unitarias exactas de upstream; 118 pruebas Blood en verde y lint limpio. Fase 1 cerrada.
- **2027-01-01 — F0-09/F0-10**: Creado `scripts/compare_xlsx.py` (comparador dorado de `.xlsx` con auto-prueba 5/5 y CLI). Fase 0 cerrada: 58 pruebas Blood en verde, contratos congelados documentados. Los lotes F0-06b corrigieron errores de compresión, duplicados/NUL y añadieron pruebas de 0 entradas, datos binarios y 65535 entradas.
- **2027-01-01 — F0-06b/F0-07/F0-08**: Endurecido ZIP (errores de compresión, duplicados/NUL, casos borde y 65535 entradas), decidido reemplazo de `hash_table.c` por `Map`/`Set` de `std`, y portado `shared_strings.c` con XML exacto validado contra pruebas upstream. 58 pruebas en verde.
- **2027-01-01 — F0-06a**: Portado escritor ZIP en memoria (`src/zip_writer.blood`, `src/zip_writer_tests.blood`) con CRC32, deflate raw vía `std.compress.deflate`, ZIP32/ZIP64 y fechas DOS deterministas; validado externamente con Python `zipfile` (ZIP32 y ZIP64 forzado, `testzip()` correcto).
- **2027-01-01 — F0-04/F0-05**: Portados MD5 puro (`src/md5.blood`, `src/md5_tests.blood`) y `xmlwriter.c` (`src/xmlwriter.blood`, `src/xmlwriter_tests.blood`). 39 pruebas en verde.
- **2027-01-01 — F0-03**: Portado `utility.c` (validación y serialización de fechas Excel 1900/1904, unixtime, versión 1.2.5/125 y `hash_password`) a `src/utility_date.blood`; pruebas en `src/utility_date_tests.blood` (23 pruebas totales en verde).
- **2027-01-01 — F0-02**: Portado `utility.c` (coordenadas A1, rangos, nombres, UTF-8/UTF-16, comillas de hoja, `strerror`) a `src/utility.blood`; pruebas en `src/utility_tests.blood`. `blood check && blood lint && blood test` en verde.
- **2027-01-01 — F0-01**: Portado `common.h` a `src/types.blood`, `src/error.blood`, `src/consts.blood`; creado `docs/CONTRATOS_NUCLEO.md`; pruebas en `src/core_tests.blood`. Auditoría corrigió cotas de `Row`/`Col` a índices máximos válidos (1048575/16383). `blood check && blood lint && blood test` en verde.
