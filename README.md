# bxlsxwriter

![Blood](https://img.shields.io/badge/lenguaje-Blood-1f6feb)
![Dependencias](https://img.shields.io/badge/dependencias-0-2ea043)
![Licencia](https://img.shields.io/badge/licencia-FreeBSD-2ea043)

Generación de archivos Excel (`.xlsx`) escrita **100 % en Blood puro**, sin dependencias
externas (`deps: []`). `bxlsxwriter` es un portado completo de
[`libxlsxwriter`](https://github.com/jmcnamara/libxlsxwriter) `v1.2.5` con una fachada
pública ergonómica y optimizaciones que lo hacen **entre 1,26x y 10,55x más rápido que
la versión original en C** según la operación medida.

```blood
let wb = bxlsxwriter.Workbook.new()
let hoja = wb.add_worksheet("Ventas")?
wb.write_str_a1(hoja, "A1", "Producto", .None)?
wb.write_str_a1(hoja, "B1", "Importe", .None)?
wb.write_str_a1(hoja, "A2", "Café", .None)?
wb.write_number_a1(hoja, "B2", 1250.50, .None)?
wb.write_formula_a1(hoja, "B3", "=SUM(B1:B2)", .None)?
wb.save("ventas.xlsx")?
```

## Contenido

- [Características](#características)
- [Rendimiento](#rendimiento)
- [Requisitos e instalación](#requisitos-e-instalación)
- [Inicio rápido](#inicio-rápido)
- [Ejemplos de uso](#ejemplos-de-uso)
- [API pública](#api-pública)
- [Ejemplos incluidos](#ejemplos-incluidos)
- [Estructura del proyecto](#estructura-del-proyecto)
- [Pruebas y verificación](#pruebas-y-verificación)
- [Reproducir los benchmarks](#reproducir-los-benchmarks)
- [Contribuir](#contribuir)
- [Licencia](#licencia)

## Características

- **Cero dependencias externas:** solo la biblioteca estándar de Blood (`std.bytes`,
  `Vec`, `Map`, `std.compress.deflate`, `std.sys.Fs`, etc.). Sin FFI, sin C, sin zlib ni
  librerías ZIP/XML de terceros.
- **Portado completo de `libxlsxwriter` `v1.2.5`:** las 289 funciones públicas C y las
  31 utilidades tienen equivalente en Blood, y los 70 ejemplos oficiales están traducidos
  a `examples/*.blood`.
- **API pública amigable y encapsulada:** toda la superficie `pub` vive en
  `src/facade*.blood`, con handles opacos (`SheetId`, `FormatId`, `ChartId`, `TableId`),
  especificaciones fluidas (`FormatSpec`, `ChartSpec`, `TableSpec`, `ImageSpec`,
  `CommentSpec`, `ValidationSpec`, `CondFormatSpec`, `RichString`) y errores
  `XlsxError` con mensajes legibles.
- **Cobertura funcional amplia:**
  - Celdas: texto, números, booleanos, blancos, fechas/horas, fórmulas, cadenas
    enriquecidas, hipervínculos, comentarios y celdas de error.
  - Fórmulas matriciales y dinámicas (también con variantes `_a1`).
  - Formatos completos: fuente, colores, rellenos/patrones, bordes, alineación,
    formatos numéricos, protección y formatos condicionales.
  - Hojas: rangos combinados, anchos/altos, ocultar filas/columnas, paneles congelados
    y división, selección, protección, encabezados/pies, márgenes, saltos de página,
    impresión, colores de pestaña, errores ignorados y autofiltros.
  - Tablas de Excel con estilos, columnas calculadas, totales y formatos por columna.
  - Validación de datos, formato condicional (escalas, barras de datos, iconos, reglas
    de celda) e hipervínculos internos y externos.
  - Imágenes desde archivo, buffer o embebidas en celdas, fondos, y encabezados/pies con
    VML; imágenes con hipervínculo, descripción, escala y anclaje.
  - Gráficos: columnas, barras, líneas, áreas, circular, anillo, dispersión, radar y
    combinados; ejes, series, leyendas, títulos, datos, tendencias, barras de error,
    tablas de datos y hojas de gráfico (`chartsheet`).
  - VBA/macros, proyectos firmados y botones VML; propiedades del documento,
    propiedades personalizadas, nombres definidos, metadatos y rich values.
- **Rendimiento:** serialización XML directa sobre buffers `Bytes` predimensionados,
  tabla de cadenas compartidas con arena contigua y tabla hash abierta, celdas contiguas
  en `Vec`, y soporte real de `constant_memory` con streaming por filas.
- **Implementación íntegramente en español:** comentarios, docstrings, mensajes de error,
  ejemplos y documentación.

## Rendimiento

Comparativa frente a `libxlsxwriter` `v1.2.5` en C (`gcc -O3 -DNDEBUG` con
`libxlsxwriter.a` en Release) y `bxlsxwriter` en Blood (`--release --opt 3`),
con corridas intercaladas aleatorias. Valores de mediana para 5,000 filas × 10 columnas:

| Modo | `const_memory` | `libxlsxwriter` (C `-O3`) | `bxlsxwriter` (Blood) | Speedup (C / Blood) |
|---|---:|---:|---:|---:|
| `strings` | 0 | 88.57 ms | 17.20 ms | **5.15x** |
| `strings` | 1 | 45.45 ms | 11.95 ms | **3.80x** |
| `numbers` | 0 | 52.47 ms | 8.39 ms | **6.25x** |
| `numbers` | 1 | 48.19 ms | 6.47 ms | **7.44x** |
| `formulas` | 0 | 51.20 ms | 7.91 ms | **6.47x** |
| `formulas` | 1 | 45.69 ms | 6.05 ms | **7.55x** |
| `styles` | 0 | 65.63 ms | 9.31 ms | **7.05x** |
| `styles` | 1 | 59.86 ms | 7.45 ms | **8.04x** |
| `mixed` | 0 | 68.37 ms | 11.71 ms | **5.84x** |
| `mixed` | 1 | 50.16 ms | 8.20 ms | **6.12x** |

La suite también mide operaciones con imágenes, comentarios, hipervínculos, cadenas
enriquecidas, formato condicional, validación de datos, tablas y gráficos:

| Modo | `const_memory` | `libxlsxwriter` (C `-O3`) | `bxlsxwriter` (Blood) | Speedup (C / Blood) |
|---|---:|---:|---:|---:|
| `images` | 0 | 4.34 ms | 3.17 ms | **1.37x** |
| `images` | 1 | 4.39 ms | 3.06 ms | **1.44x** |
| `comments` | 0 | 63.37 ms | 20.09 ms | **3.15x** |
| `comments` | 1 | 58.19 ms | 15.59 ms | **3.73x** |
| `urls` | 0 | 29.61 ms | 12.23 ms | **2.42x** |
| `urls` | 1 | 25.82 ms | 9.53 ms | **2.71x** |
| `rich` | 0 | 100.30 ms | 10.38 ms | **9.66x** |
| `rich` | 1 | 110.58 ms | 10.48 ms | **10.55x** |
| `conditional` | 0 | 30.71 ms | 24.46 ms | **1.26x** |
| `conditional` | 1 | 28.83 ms | 20.12 ms | **1.43x** |
| `validation` | 0 | 19.75 ms | 6.21 ms | **3.18x** |
| `validation` | 1 | 17.95 ms | 4.00 ms | **4.49x** |
| `tables` | 0 | 4.09 ms | 0.95 ms | **4.31x** |
| `charts` | 0 | 15.98 ms | 3.48 ms | **4.60x** |
| `charts` | 1 | 6.45 ms | 1.17 ms | **5.53x** |

Los resultados dependen de la máquina y de la versión del compilador; puedes reproducirlos
localmente con los comandos de [Reproducir los benchmarks](#reproducir-los-benchmarks).

## Requisitos e instalación

- **Blood** `v0.0.30` o compatible ([instalación de Blood](https://github.com/anomalyco/blood)).
- **Clang 16+** para compilar ejecutables nativos.
- **Python 3** solo si deseas usar los scripts de benchmark y comparación de archivos XLSX.

`bxlsxwriter` no requiere ninguna biblioteca externa ni dependencia adicional.

### Como dependencia desde Git

Añade `bxlsxwriter` directamente con la CLI de Blood:

```bash
blood pkg add https://github.com/AnghellAntolines/bxlsxwriter.git --name bxlsxwriter --branch main --caps=Fs
```

O decláralo manualmente en el `package.blood` de tu proyecto:

```blood
Package {
    name: "mi_proyecto"
    entry: "mi_proyecto.main"
    deps: [
        Dep {
            name: "bxlsxwriter",
            source: .Git {
                url: "https://github.com/AnghellAntolines/bxlsxwriter.git",
                branch: "main",
            },
            caps: [.Fs],
        }
    ]
}
```

### Como dependencia local en un workspace

```blood
Dep {
    name: "bxlsxwriter",
    source: .Path { path: "../bxlsxwriter" },
    caps: [.Fs],
}
```

`caps: [.Fs]` es necesario únicamente si vas a llamar a `Workbook.save`; `to_bytes`
funciona sin acceso al sistema de archivos.

## Inicio rápido

Crea un archivo `src/main.blood` en tu proyecto:

```blood
namespace mi_proyecto

pub fn main() fails { bxlsxwriter.XlsxError } {
    provide { std.sys.Host } {
        let wb = bxlsxwriter.Workbook.new()
        let hoja = wb.add_worksheet("Ventas")?

        let titulo = wb.add_format(
            bxlsxwriter.FormatSpec.new()
                .bold()
                .font_size(14.0)
                .font_color(bxlsxwriter.Color.white())
                .bg_color(bxlsxwriter.Color.hex("#1F4E78"))
                .align(bxlsxwriter.Align.Center)
                .border(bxlsxwriter.BorderStyle.Thin),
        )
        let moneda = wb.add_format(
            bxlsxwriter.FormatSpec.new()
                .num_format("#,##0.00")
                .font_color(bxlsxwriter.Color.hex("#0B5394")),
        )

        wb.write_str_a1(hoja, "A1", "Producto", .Some(titulo))?
        wb.write_str_a1(hoja, "B1", "Importe", .Some(titulo))?
        wb.write_str_a1(hoja, "A2", "Café", .None)?
        wb.write_number_a1(hoja, "B2", 1250.50, .Some(moneda))?
        wb.write_str_a1(hoja, "A3", "Té", .None)?
        wb.write_number_a1(hoja, "B3", 980.25, .Some(moneda))?
        wb.write_formula_a1(hoja, "B4", "=SUM(B2:B3)", .Some(moneda))?
        wb.merge_range_a1(hoja, "A5:B5", "Total calculado", .Some(titulo))?
        wb.set_column_width(hoja, 0, 24.0)?
        wb.set_column_width(hoja, 1, 16.0)?
        wb.freeze_panes(hoja, 1, 0)?
        wb.set_landscape(hoja)?
        wb.save("ventas.xlsx")?
    }
}
```

Ejecuta y verifica:

```bash
blood check
blood run
```

Se generará `ventas.xlsx` en el directorio de trabajo.

## Ejemplos de uso

Los fragmentos siguientes usan los nombres públicos de la fachada; dentro de un paquete
consumidor puedes calificarlos con `bxlsxwriter.` o, si tu módulo está en el mismo
namespace del ejemplo, usar los nombres directamente. En `examples/` encontrarás
versiones completas y compilables de todos los casos.

### Formatos, fechas y celdas

```blood
let wb = bxlsxwriter.Workbook.new()
let ws = wb.add_worksheet("Datos")?

let fecha = wb.add_format(bxlsxwriter.FormatSpec.new().num_format("yyyy-mm-dd"))
let centrado = wb.add_format(bxlsxwriter.FormatSpec.new().bold().align(bxlsxwriter.Align.Center))

wb.write_str_a1(ws, "A1", "Fecha", .Some(centrado))?
let dt = bxlsxwriter.ExcelDateTime.new(2026, 1, 1, 12, 0, 0.0)
wb.write_datetime_a1(ws, "A2", dt, .Some(fecha))?
wb.write_formula_num_a1(ws, "B2", "=YEAR(A2)", .None, 2026.0)?
wb.write_boolean_a1(ws, "C2", true, .None)?
wb.write_url_a1(ws, "D2", "https://example.com", .None)?
wb.save("datos.xlsx")?
```

### Gráficos

```blood
let wb = bxlsxwriter.Workbook.new()
let ws = wb.add_worksheet("Datos")?
for row in 0..5u64 {
    wb.write_number(ws, row, 0, (row + 1).to_f64(), .None)?
    wb.write_number(ws, row, 1, ((row + 1) * 10).to_f64(), .None)?
}

let chart = wb.add_chart(
    bxlsxwriter.ChartSpec.new(bxlsxwriter.ChartKind.Column)
        .title("Ventas")
        .series(
            bxlsxwriter.ChartSeriesSpec.new()
                .categories(r"=Datos!$A$1:$A$5")
                .values(r"=Datos!$B$1:$B$5"),
        ),
)
wb.insert_chart_a1(ws, chart, "D2")?
wb.save("grafico.xlsx")?
```

### Tablas de Excel

```blood
let wb = bxlsxwriter.Workbook.new()
let ws = wb.add_worksheet("Tabla")?

wb.write_str_a1(ws, "A1", "Producto", .None)?
wb.write_str_a1(ws, "B1", "Importe", .None)?
wb.write_str_a1(ws, "A2", "Café", .None)?
wb.write_number_a1(ws, "B2", 1250.50, .None)?

let tabla = bxlsxwriter.TableSpec.new()
    .total_row()
    .column(
        bxlsxwriter.TableColumnSpec.new()
            .header("Producto")
            .total_string("Total"),
    )
    .column(
        bxlsxwriter.TableColumnSpec.new()
            .header("Importe")
            .total(bxlsxwriter.TableTotal.Sum),
    )
wb.add_table_a1(ws, "A1:B3", tabla)?
wb.save("tabla.xlsx")?
```

### Imágenes, comentarios y cadenas enriquecidas

```blood
let wb = bxlsxwriter.Workbook.new()
let ws = wb.add_worksheet("Contenido")?
let negrita = wb.add_format(bxlsxwriter.FormatSpec.new().bold())
let cursiva = wb.add_format(bxlsxwriter.FormatSpec.new().italic())

wb.insert_image_a1(
    ws,
    "A1",
    "examples/assets/logo.png",
    bxlsxwriter.ImageSpec.new().scale(0.5, 0.5).description("Logotipo"),
)?
wb.write_comment_a1(ws, "C1", "Comentario de revisión")?
wb.write_rich_string_a1(
    ws,
    "A10",
    bxlsxwriter.RichString.new()
        .text("Texto en ")
        .styled("negrita", negrita)
        .text(" y ")
        .styled("cursiva", cursiva),
    .None,
)?
wb.save("contenido.xlsx")?
```

### Modo `constant_memory` para hojas grandes

```blood
let wb = bxlsxwriter.Workbook.new().constant_memory(true)
let ws = wb.add_worksheet("Grande")?

for row in 0..1_000_000u64 {
    wb.write_number(ws, row, 0, row.to_f64(), .None)?
}
wb.save("grande.xlsx")?
```

En este modo el XML de la hoja se escribe en streaming por filas para reducir el uso de
memoria. Las tablas no están soportadas en `constant_memory`, igual que en
`libxlsxwriter`.

### Salida en memoria

Si no quieres escribir a disco, `to_bytes` devuelve el archivo `.xlsx` completo como
`std.bytes.Bytes`:

```blood
let bytes = wb.to_bytes()?
let contenido = bytes.view_of()
```

### Verificación de un XLSX generado

```bash
python3 -c "import zipfile; print(zipfile.ZipFile('ventas.xlsx').testzip())"
```

`scripts/compare_xlsx.py` permite comparar dos archivos `.xlsx` componente a componente
contra los archivos dorados de `libxlsxwriter`.

## API pública

La fachada está repartida en `src/facade*.blood`. Sus tipos y operaciones principales:

| Área | Tipos y operaciones |
|---|---|
| Libro | `Workbook` (`new`, `constant_memory`, `add_worksheet`, `add_format`, `add_chart`, `add_chartsheet`, `add_table`, `add_validation`, `add_conditional_format`, `define_name`, `set_properties`, `protect`, `to_bytes`, `save`) |
| Celdas | `write_str`, `write_number`, `write_formula`, `write_boolean`, `write_blank`, `write_datetime`, `write_url`, `merge_range`, `write_rich_string` y variantes `_a1` / `_opt` / `_num` / `_str` |
| Formatos | `FormatSpec`, `FormatId`, `Color`, `Align`, `BorderStyle`, `Pattern`, `FontScript`, `DiagonalBorder`, `TableStyle`, `TableTotal` |
| Hojas | Posición y visibilidad (`activate`, `select`, `hide`, `set_first_sheet`), `freeze_panes`, `split_panes`, `set_row`, `set_column`, `print_area`, `repeat_rows`, `repeat_columns`, `set_header`, `set_footer`, `protect_with_options`, `ignore_errors` |
| Tablas y filtros | `TableSpec`, `TableColumnSpec`, `TableId`, `FilterRuleSpec`, `AutoFilterCriteria`, `FilterLogic` |
| Reglas | `ValidationSpec`, `ValidationType`, `ValidationCriteria`, `CondFormatSpec`, `IconStyle`, `DataBarAxis`, `DataBarDirection`, `TimePeriod`, `AverageRule` |
| Imágenes y objetos | `ImageSpec`, `ImageAnchor`, `CommentSpec`, `CommentVisibility`, `ButtonSpec`, `HeaderFooterSpec`, `ProtectionSpec`, `OutlineSettings`, `RowColumnOptions` |
| Gráficos | `ChartSpec`, `ChartKind`, `ChartSeriesSpec`, `ChartAxisSpec`, `ChartInsertSpec`, `ChartFontSpec`, `ChartLineSpec`, `ChartFillSpec`, `ChartPatternSpec`, `ChartDataLabelSpec`, `ChartErrorBarsSpec`, `ChartLayoutSpec`, `ChartPointSpec`, `ChartTableGridSpec` |
| Documento y utilidades | `DocumentProperties`, `ExcelDateTime`, `RichString`, `RichStringPart`, `SheetId`, `ChartId`, `XlsxError`; helpers de coordenadas, rangos, fechas y hash en `src/facade_util.blood` |

## Ejemplos incluidos

El directorio `examples/` contiene **73 ejemplos compilables** en Blood. La mayoría son
traducciones directas de los ejemplos oficiales de `libxlsxwriter` (`v1.2.5`):

- **Básicos:** `hello`, `hola_mundo`, `demo`, `ventas`, `utf8`, `tutorial1..3`, `anatomy`.
- **Formatos y celdas:** `format_font`, `format_num_format`, `diagonal_border`,
  `dates_and_times01..04`, `rich_strings`, `merge_rich_string`, `hyperlinks`,
  `comments1..2`, `lambda`.
- **Hojas y diseño:** `panes`, `outline`, `outline_collapsed`, `hide_row_col`, `hide_sheet`,
  `tab_colors`, `headers_footers`, `watermark`, `background`, `worksheet_protection`,
  `data_validate`, `conditional_format1..2`, `autofilter`, `ignore_errors`, `dynamic_arrays`.
- **Datos y análisis:** `tables`, `defined_name`, `array_formula`, `merge_range`, `macro`,
  `doc_properties`, `doc_custom_properties`, `constant_memory`, `output_buffer`, `paridad_hoja`.
- **Imágenes:** `images`, `image_buffer`, `embed_images`, `embed_image_buffer`.
- **Gráficos y chartsheets:** `chart`, `chart_area`, `chart_bar`, `chart_clustered`,
  `chart_column`, `chart_data_labels`, `chart_data_table`, `chart_data_tools`,
  `chart_doughnut`, `chart_fonts`, `chart_line`, `chart_pattern`, `chart_pie`,
  `chart_pie_colors`, `chart_radar`, `chart_scatter`, `chart_styles`,
  `chart_working_with_example`, `chartsheet`.

Cada ejemplo expone una función pública que recibe la ruta de salida; consulta el propio
archivo para ver su nombre y firma. Para comprobar que todos compilan:

```bash
blood check examples/*.blood
```

## Estructura del proyecto

```text
.
├── package.blood          Manifiesto del paquete (`deps: []`)
├── lib.blood              Raíz del namespace `bxlsxwriter`
├── src/
│   ├── facade*.blood      Única API pública (`pub`)
│   ├── facade_*_tests.blood Pruebas de la fachada
│   ├── *.blood            Núcleo XLSX privado (`priv`), portado de libxlsxwriter
│   └── *_tests.blood      Pruebas unitarias y de integración
├── examples/              73 ejemplos compilables y activos de prueba
├── bench/                 Benchmarks Blood vs. libxlsxwriter en C
└── scripts/
    ├── setup_upstream.sh  Clona `libxlsxwriter v1.2.5` para referencia/benchmarks
    ├── audit_port.py      Auditoría estática de cobertura y encapsulación
    └── compare_xlsx.py    Comparador XML/componentes de archivos `.xlsx`
```

El núcleo se organiza en dos capas:

1. **Fachada pública (`src/facade*.blood`)**: traduce la API fluida a las operaciones del
   núcleo, valida argumentos, cachea formatos/cadenas y convierte errores internos a
   `XlsxError`.
2. **Núcleo privado (`lib.blood`, `src/*.blood`)**: implementación del formato OOXML
   (escritor XML, empaquetado ZIP/Deflate/CRC32, `shared_strings`, estilos, hojas,
   dibujos, VML, comentarios, tablas, gráficos, chartsheets, metadatos, rich values y
   VBA). Conserva referencias entre paréntesis a los archivos y funciones originales de
   `libxlsxwriter` para mantener la trazabilidad 1:1.

## Pruebas y verificación

Requisitos para ejecutar la verificación completa:

```bash
blood check
blood lint
blood test
blood check examples/*.blood
```

Estado actual: **388 pruebas en verde**, `blood check` limpio y `blood lint` con 0
hallazgos.

La auditoría estática de cobertura y encapsulación es opcional y requiere clonar el
código de referencia de `libxlsxwriter`:

```bash
bash scripts/setup_upstream.sh
python3 scripts/audit_port.py
```

## Reproducir los benchmarks

Los benchmarks requieren clonar `libxlsxwriter v1.2.5` y contar con `cmake`, `gcc` y
`zlib` para compilar el binario C de referencia (solo para la comparativa; `bxlsxwriter`
no usa C ni dependencias externas):

```bash
bash scripts/setup_upstream.sh
bash bench/build_bench.sh /tmp/opencode/bxlsxwriter-bench
python3 bench/run_compare.py /tmp/opencode/bxlsxwriter-bench 5000 10 7
python3 bench/run_compare.py /tmp/opencode/bxlsxwriter-bench 5000 10 5 \
  images,comments,urls,rich,conditional,validation,tables,charts
```

## Contribuir

¡Las contribuciones son bienvenidas! Si quieres reportar un error, proponer una mejora,
portar un detalle pendiente o añadir pruebas y ejemplos, abre un issue o un pull request.

Reglas del proyecto que toda contribución debe respetar:

1. **Cero dependencias externas:** `package.blood` debe permanecer con `deps: []`.
   No se añaden wrappers C, ni zlib, ni librerías ZIP/XML de terceros; toda la lógica se
   apoya en la biblioteca estándar de Blood (`std`).
2. **Fachada pública y núcleo privado:** toda la superficie `pub` vive en
   `src/facade*.blood`. El código portado en `lib.blood` y en el resto de `src/*.blood`
   es `priv` y no debe exponerse en firmas públicas ni contener marcas `Deprecated:`.
   No se exponen tipos internos del núcleo en la API pública: usa handles opacos
   (`SheetId`, `FormatId`, `ChartId`, `TableId`) y `XlsxError`.
3. **Portado transparente y trazable:** toma como referencia `upstream/libxlsxwriter`
   `v1.2.5` y conserva comentarios de trazabilidad como
   `(workbook.c: workbook_add_worksheet)` en el núcleo. No se inventan formatos OOXML
   sin contrastarlos con los archivos dorados de `libxlsxwriter`.
4. **Rendimiento como requisito:** usa `std.bytes.Bytes` y slices `[u8]` con buffers
   predimensionados (`Bytes.with_capacity`), evita copias innecesarias en XML/ZIP y
   prefiere `Vec<T>` planos, índices `u64` y `Map<K, V>` frente a listas enlazadas o
   estructuras con punteros.
5. **Pruebas antes de enviar:** ejecuta y deja en verde:

   ```bash
   blood check && blood lint && blood test
   ```

   Añade pruebas en el archivo `*_tests.blood` correspondiente o en
   `src/facade_tests.blood`, y ejemplos compilables en `examples/` cuando añadas
   funcionalidad pública. Comprueba también que `blood check examples/*.blood` siga
   pasando.
6. **Documentación en español:** docstrings (`///`), comentarios (`//`), ejemplos y
   guías deben escribirse en español claro, sin emojis ni jerga innecesaria en el código.
7. **Cambios acotados:** un pull request debe resolver un objetivo concreto y cerrado;
   evita mezclar refactors no relacionados. Si modificas el comportamiento, actualiza
   las pruebas, los ejemplos y este README.

Para preparar el entorno de referencia y ejecutar la auditoría:

```bash
git clone https://github.com/AnghellAntolines/bxlsxwriter.git
cd bxlsxwriter
bash scripts/setup_upstream.sh   # opcional: solo para auditoría/benchmarks
blood check && blood lint && blood test
```

## Licencia

`bxlsxwriter` se distribuye bajo la licencia FreeBSD, al igual que `libxlsxwriter` en el
que está basado. Consulta [LICENSE](LICENSE) para el texto completo.
