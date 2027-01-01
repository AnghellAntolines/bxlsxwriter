# Contratos del núcleo (`bxlsxwriter`)

Este documento congela los tipos, códigos de error, constantes y firmas compartidas del núcleo privado (`priv`) en `src/*.blood`. Los lotes posteriores **no deben modificar** estos contratos sin un lote de contrato independiente aprobado.

---

## 1. Tipos base e IDs opacos (`src/types.blood`)

- **Alias de coordenadas y color:**
  - `priv type Row = u32 where self <= 1048575` (`common.h: lxw_row_t`)
  - `priv type Col = u16 where self <= 16383` (`common.h: lxw_col_t`)
  - `priv type ColorRgb = u32 where self <= 0xFFFFFFFF` (`format.h: lxw_color_t`)
- **Identificadores opacos `Copy` + `Eq` (respaldados por `u64` para indexación plana en `Vec`):**
  - `priv struct SheetId { priv index: u64 }` (`sheet_id_new`, `sheet_id_u64`)
  - `priv struct FormatId { priv index: u64 }` (`format_id_new`, `format_id_u64`)
  - `priv struct ChartId { priv index: u64 }` (`chart_id_new`, `chart_id_u64`)
  - `priv struct TableId { priv index: u64 }` (`table_id_new`, `table_id_u64`)
- **Tipos auxiliares de `common.h`:**
  - `priv enum LxwBoolean` (`False`, `True`, `ExplicitFalse`)
  - `priv enum CustomPropertyType` (`None`, `String`, `Double`, `Integer`, `Boolean`, `Datetime`)
  - `priv struct DateTime` (`year: i32`, `month: i32`, `day: i32`, `hour: i32`, `min: i32`, `sec: f64`; `datetime_new`)
- **Tipos de celda (`worksheet.h: enum cell_types`):**
  - `priv enum CellType`: `NumberCell`, `StringCell`, `InlineStringCell`, `InlineRichStringCell`, `FormulaCell`, `ArrayFormulaCell`, `DynamicArrayFormulaCell`, `BlankCell`, `BooleanCell`, `ErrorCell`, `Comment`, `HyperlinkUrl`, `HyperlinkInternal`, `HyperlinkExternal`
- **Enums de formato (`format.h`):**
  - `priv enum FormatUnderline`: `None`, `Single`, `Double`, `SingleAccounting`, `DoubleAccounting`
  - `priv enum FormatScript`: `Superscript`, `Subscript`
  - `priv enum FormatAlignment`: `None`, `Left`, `Center`, `Right`, `Fill`, `Justify`, `CenterAcross`, `Distributed`, `VerticalTop`, `VerticalBottom`, `VerticalCenter`, `VerticalJustify`, `VerticalDistributed`
  - `priv enum FormatDiagonalType`: `Up`, `Down`, `UpDown`
  - `priv enum DefinedColor` (+ `defined_color_to_rgb(DefinedColor) -> ColorRgb`)
  - `priv enum FormatPattern`: `None`..`Gray0625`
  - `priv enum FormatBorder`: `None`..`SlantDashDot`

---

## 2. Errores del núcleo (`src/error.blood`)

- `priv enum LxwErrorCode`: mapeo 1:1 de `enum lxw_error` (`common.h`), desde `NoError` (0) hasta `ImageDimensions` (28).
- Funciones congeladas:
  - `priv fn lxw_error_code_num(err: LxwErrorCode) -> u32`
  - `priv fn lxw_error_is_ok(err: LxwErrorCode) -> bool`
  - `priv fn lxw_error_to_xlsx(err: LxwErrorCode, detail: str) -> XlsxError` (convierte errores internos del núcleo al tipo público `XlsxError` definido en `src/facade.blood`).

---

## 3. Constantes OOXML (`src/consts.blood`)

- **Límites de hoja:** `LXW_ROW_MAX` (`1048576`), `LXW_COL_MAX` (`16384`), `LXW_COL_META_MAX` (`128`), `LXW_HEADER_FOOTER_MAX` (`255`), `LXW_MAX_NUMBER_URLS` (`65530`), `LXW_BREAKS_MAX` (`1023`).
- **Dimensiones por defecto:** `LXW_DEF_COL_WIDTH` (`8.43`), `LXW_DEF_ROW_HEIGHT` (`15.0`), `LXW_DEF_COL_WIDTH_PIXELS` (`64`), `LXW_DEF_ROW_HEIGHT_PIXELS` (`20`).
- **Longitudes y buffers:** `LXW_MD5_SIZE` (`16`), `LXW_SHEETNAME_MAX` (`31`), `LXW_MAX_SHEETNAME_LENGTH` (`127`), `LXW_MAX_COL_NAME_LENGTH` (`5`), `LXW_MAX_ROW_NAME_LENGTH` (`9`), `LXW_MAX_CELL_NAME_LENGTH` (`14`), `LXW_MAX_CELL_RANGE_LENGTH` (`28`), `LXW_MAX_FORMULA_RANGE_LENGTH` (`155`), `LXW_DATETIME_LENGTH` (`20`), `LXW_GUID_LENGTH` (`40`), `LXW_FILENAME_LENGTH` (`128`).
- **Orientación y formato:** `LXW_PORTRAIT` (`1`), `LXW_LANDSCAPE` (`0`), `LXW_COLOR_UNSET`, `LXW_COLOR_MASK`, `LXW_COLOR_BLACK_FLAG`, `LXW_MIN_FONT_SIZE`, `LXW_MAX_FONT_SIZE`, `LXW_DEFAULT_FONT_NAME`, `LXW_DEFAULT_FONT_FAMILY`, `LXW_DEFAULT_FONT_THEME`.
- **Esquemas OOXML:** `LXW_SCHEMA_MS`, `LXW_SCHEMA_ROOT`, `LXW_SCHEMA_DRAWING`, `LXW_SCHEMA_OFFICEDOC`, `LXW_SCHEMA_PACKAGE`, `LXW_SCHEMA_DOCUMENT`, `LXW_SCHEMA_CONTENT`.

---

## 4. Decisión sobre `hash_table.c` (lote F0-07)

No se porta `src/hash_table.c` como archivo propio. El núcleo usa directamente las colecciones de `std` (`Map<K, V>`, `Set<K>`, `Vec<T>`) con índices planos `u64`:

- Deduplicación de cadenas compartidas: tabla hash abierta sobre índices + arena contigua de bytes (`src/shared_strings.blood`), preservando la API congelada de `Sst`.
- Nombres de entradas ZIP: `Set<str>` (`src/zip_writer.blood`).
- Los mapas/índices de hojas, formatos, tablas y gráficos usarán `Vec<T>` + `Map` cuando el acceso sea por clave.

Motivo: mejor localidad de caché, cero nodos enlazados y una sola implementación mantenida en `std`, tal como exige la regla de cero dependencias redundantes.

## 5. Contratos congelados de módulos F0

- `src/utility.blood`: coordenadas A1, rangos, UTF-8/UTF-16, comillas de hoja, `strerror`.
- `src/utility_date.blood`: validación/serialización de fechas Excel 1900/1904, unixtime, versión y `hash_password`.
- `src/md5.blood`: `Md5Ctx`, `md5_init/update/final`, `md5_bytes`, `md5_hex`, `md5_str_hex`.
- `src/xmlwriter.blood`: `XmlWriter`, `XmlAttr`, funciones `xml_*`, escapes y `xml_attr_*`.
- `src/zip_writer.blood`: `ZipWriter`, `zip_writer_new/new_zip64`, `zip_add_entry`, `zip_add_entry_stored`, `zip_add_entry_auto`, `zip_writer_finish`, `crc32`; rechaza nombres duplicados o con NUL.
- `src/shared_strings.blood`: `Sst`, `sst_new`, `sst_get_index`, `sst_string_count`, `sst_unique_count`, `sst_element_index`, `sst_assemble_xml_file`.

---

## 6. Modelo base de hoja de cálculo (`src/worksheet_model.blood`, lote F2-00)

Sustituye los árboles RB y listas enlazadas (`STAILQ`) de `worksheet.h` por `Vec<T>` planos ordenados y `Map<K, V>` de `std`, referenciando formatos mediante `Option<FormatId>`.

- **Enums congelados (`worksheet.h`):**
  - `priv enum PaneType`: `NoPanes`, `FreezePanes`, `SplitPanes`, `FreezeSplitPanes`
  - `priv enum Gridlines`: `HideAllGridlines`, `ShowScreenGridlines`, `ShowPrintGridlines`, `ShowAllGridlines`
  - `priv enum CommentDisplayType`: `Default`, `Hidden`, `Visible`
  - `priv enum ObjectPosition`: `Default`, `MoveAndSize`, `MoveDontSize`, `DontMoveDontSize`, `MoveAndSizeAfter`
  - `priv enum IgnoreError`: `NumberStoredAsText`, `EvalError`, `FormulaDiffers`, `FormulaRange`, `FormulaUnlocked`, `EmptyCellReference`, `ListDataValidation`, `CalculatedColumn`, `TwoDigitTextYear`
  - `priv enum ImagePosition`: `HeaderLeft`, `HeaderCenter`, `HeaderRight`, `FooterLeft`, `FooterCenter`, `FooterRight`
- **Celdas y filas:**
  - `priv enum CellValue`: `Blank`, `Number(f64)`, `StringIndex(u32)`, `InlineString(str)`, `InlineRichString(str)`, `Formula { formula: str, result: f64 }`, `ArrayFormula { formula: str, range: Option<str>, result: f64, is_dynamic: bool }`, `Boolean(bool)`, `Error(u8)`, `HyperlinkUrl { url: str, display: Option<str>, tooltip: Option<str> }`, `HyperlinkInternal { url: str, display: Option<str>, tooltip: Option<str> }`, `HyperlinkExternal { url: str, display: Option<str>, tooltip: Option<str> }`, `Comment { text: str, author: Option<str> }`
  - `priv struct CellData`: `row_num: Row`, `col_num: Col`, `format: Option<FormatId>`, `value: CellValue`
  - `priv struct RowData`: `row_num: Row`, `height: f64`, `format: Option<FormatId>`, `hidden: bool`, `level: u8`, `collapsed: bool`, `row_changed: bool`, `data_changed: bool`, `height_changed: bool`, `cells: Vec<CellData>` (ordenadas por `col_num` ascendente)
- **Estructuras auxiliares y diferidas:**
  - `priv struct RowColOptions`: `hidden: bool`, `level: u8`, `collapsed: bool`
  - `priv struct ColOption`: `firstcol: Col`, `lastcol: Col`, `width: f64`, `format: Option<FormatId>`, `hidden: bool`, `level: u8`, `collapsed: bool`
  - `priv struct ColData`: `width: Option<f64>`, `format: Option<FormatId>`
  - `priv struct MergedRange`: `first_row: Row`, `last_row: Row`, `first_col: Col`, `last_col: Col`
  - `priv struct Selection`: `pane: str`, `active_cell: str`, `sqref: str`
  - `priv struct Panes`: `pane_type: PaneType`, `first_row: Row`, `first_col: Col`, `top_row: Row`, `left_col: Col`, `x_split: f64`, `y_split: f64`
  - `priv struct Protection`: flags booleanos de `lxw_protection_obj`, `is_configured: bool`, `hash: str`
  - `priv struct RepeatRows` (`in_use`, `first_row`, `last_row`), `priv struct RepeatCols` (`in_use`, `first_col`, `last_col`), `priv struct PrintArea` (`in_use`, `first_row`, `last_row`, `first_col`, `last_col`), `priv struct Autofilter` (`in_use`, `has_rules`, `first_row`, `last_row`, `first_col`, `last_col`)
  - Referencias diferidas mínimas: `DataValidationRef`, `ConditionalFormatRef`, `WorksheetObjectRef`, `CommentObjRef`, `FilterRuleRef`
- **Contenedor principal `priv struct WorksheetData`:**
  - Identidad y estado: `name`, `quoted_name`, `index`, `active`, `selected`, `hidden`, `is_chartsheet`
  - Dimensiones: `dim_rowmin: u32` (`LXW_ROW_MAX`), `dim_rowmax: u32` (`0`), `dim_colmin: u16` (`LXW_COL_MAX`), `dim_colmax: u16` (`0`)
  - Tablas ordenadas: `rows: Vec<RowData>`, `hyperlinks: Vec<RowData>`, `comments: Vec<RowData>`
  - Metadatos de columna: `col_options: Vec<ColOption>`, `col_sizes: Vec<Option<f64>>`, `col_formats: Vec<Option<FormatId>>`, `col_size_changed`, `row_size_changed`
  - Colecciones y enlaces: `merged_ranges`, `selections`, `data_validations`, `conditional_formats`, `image_props`, `embedded_image_props`, `chart_data`, `table_objs`, `comment_objs`, `filter_rules`, `drawing_rel_ids`, `vml_drawing_rel_ids`, `external_*`, `hbreaks`, `vbreaks`
  - Página, vista, márgenes, paneles, protección, autofiltro, impresión y comentarios: equivalentes 1:1 a `lxw_worksheet` con defaults de `lxw_worksheet_new`
- **Helpers congelados:**
  - `priv fn panes_default() -> Panes`, `protection_default() -> Protection`, `repeat_rows_default() -> RepeatRows`, `repeat_cols_default() -> RepeatCols`, `print_area_default() -> PrintArea`, `autofilter_default() -> Autofilter`
  - `priv fn row_data_new(row_num: Row) -> RowData`
  - `priv fn cell_data_new(row_num: Row, col_num: Col, move value: CellValue, format: Option<FormatId>) -> CellData`
  - `priv fn cell_type_of(cell: CellData) -> CellType`
  - `priv fn worksheet_data_new(index: u16, name: str, quoted_name: str) -> WorksheetData`
  - `priv fn row_find_in(rows: [RowData], row_num: Row) -> Option<u64>`
  - `priv fn row_find(ws: WorksheetData, row_num: Row) -> Option<u64>`
  - `priv fn row_get_or_create_in(mut rows: Vec<RowData>, row_num: Row) -> u64`
  - `priv fn row_get_or_create(mut ws: WorksheetData, row_num: Row) -> u64`
  - `priv fn cell_find(row: RowData, col_num: Col) -> Option<u64>`
  - `priv fn row_insert_cell(mut row: RowData, move cell: CellData)`
  - `priv fn worksheet_insert_cell(mut ws: WorksheetData, move cell: CellData)`
  - `priv fn worksheet_find_cell(ws: WorksheetData, row_num: Row, col_num: Col) -> Option<view CellData>`
  - `priv fn update_dimensions(mut ws: WorksheetData, row_num: Row, col_num: Col, ignore_row: bool, ignore_col: bool) -> LxwErrorCode`
  - `priv fn worksheet_set_col_size(mut ws: WorksheetData, col: Col, width: f64)`
  - `priv fn worksheet_get_col_size(ws: WorksheetData, col: Col) -> Option<f64>`
  - `priv fn worksheet_set_col_format(mut ws: WorksheetData, col: Col, format: FormatId)`
  - `priv fn worksheet_get_col_format(ws: WorksheetData, col: Col) -> Option<FormatId>`
  - `priv fn worksheet_add_col_option(mut ws: WorksheetData, opt: ColOption)`
  - `priv fn worksheet_find_col_option(ws: WorksheetData, col: Col) -> Option<view ColOption>`
