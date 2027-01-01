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

- Deduplicación de cadenas compartidas: `Map<str, u64>` (`src/shared_strings.blood`).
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
