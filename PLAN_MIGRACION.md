# Plan de migración por lotes cortos (`libxlsxwriter` v1.2.5 → `bxlsxwriter` en Blood puro)

Este documento define **cómo** portar `upstream/libxlsxwriter` a Blood y cómo construir la fachada pública amigable. Está diseñado para que la ejecución la hagan **IAs pequeñas con esfuerzo medio**, que trabajan mejor con contexto acotado, instrucciones cerradas y lotes que se pueden terminar y verificar en una sola sesión.

El **estado** de cada lote no se guarda aquí: se guarda en [PORT_REGISTRY.md](PORT_REGISTRY.md). Este documento es la estrategia estable y la cola ordenada de trabajo.

---

## 1. Reglas de oro del proyecto

1. **Cero dependencias externas.** `package.blood` permanece con `deps: []`. No FFI, no C, no zlib, no librerías ZIP/XML de terceros. Solo `std` de Blood (`std.bytes`, `Vec`, `Map`, `std.compress.deflate`, `std.sys.Fs`, etc.).
2. **Portado 1:1 desde `upstream/libxlsxwriter` (`v1.2.5`).** Cada función portada conserva trazabilidad con el original mediante comentario `(archivo.c: funcion_original)`. No se inventan comportamientos ni se “mejora” el formato OOXML sin verificar contra los archivos dorados de `upstream/libxlsxwriter/test/functional/xlsx_files/`.
3. **Rendimiento como requisito.** Sustituir `STAILQ`/`RB_TREE` por `Vec<T>` planos, `Map<K, V>` e índices `u64`. Escribir XML directo en `Bytes.with_capacity(...)`. Cero copias innecesarias.
4. **Fachada como única API pública.** Solo `src/facade*.blood` contiene `pub`. El núcleo (`lib.blood` y demás `src/*.blood`) es `priv`, sin exponer tipos internos en firmas públicas.
5. **Documentación en español.** Comentarios, docstrings, pruebas y ejemplos en español claro.
6. **Verificación obligatoria.** Todo lote termina con `blood check && blood lint && blood test` en verde. Nunca se entrega un lote con errores, tests fallando o “lo arreglo en el siguiente”.
7. **Un lote = un cambio cerrado.** No se mezclan dos módulos no relacionados ni refactors oportunistas.

---

## 2. Diagnóstico de partida

- `upstream/libxlsxwriter/src/`: **26 archivos `.c`**, **34,552 líneas**; cabeceras en `upstream/libxlsxwriter/include/xlsxwriter/`.
- Terceros a reemplazar: `minizip` (ZIP), `md5`, `tmpfileplus` (buffers en memoria), `queue.h`/`tree.h` (`Vec`/`Map`).
- Pruebas de referencia disponibles en upstream:
  - `test/unit/` (27 módulos): pruebas unitarias por componente.
  - `test/functional/src/`: **809 programas C** de comportamiento y `test/functional/xlsx_files/`: **757 archivos `.xlsx` dorados** para comparar XML componente a componente.
  - `examples/`: ejemplos oficiales de uso.
- Estado actual del repo: Fase 0 completada; solo existen el esqueleto `src/facade.blood`, `lib.blood`, pruebas mínimas, `examples/hola_mundo.blood` y `bench/`. **Ningún módulo del núcleo está portado todavía.**

---

## 3. Reglas de ejecución para IAs pequeñas (esfuerzo medio)

### 3.1 Tamaño máximo de un lote

Un lote es la **unidad mínima que se puede asignar, completar y verificar sin ayuda externa**. Debe cumplir:

| Límite | Valor |
|---|---|
| Código C equivalente | **≤ 500–600 líneas** (o ≤ 8 funciones cohesivas del mismo archivo C) |
| Archivos Blood nuevos | **≤ 2** |
| Archivos Blood modificados | **≤ 2** (idealmente 1) |
| Archivos de pruebas tocados | **≤ 1** |
| Módulos C de origen | **1** (o 2 solo si son pareja inseparable ya definida, p. ej. `format.c` + su test) |
| Dependencias externas nuevas | **0** |

Si al estimar el lote no entra en estos límites, **se parte en sub-lotes** antes de empezar (p. ej. `worksheet.c` se divide por responsabilidad y en archivos `src/worksheet_*.blood`). No se entrega un lote a medias ni con funciones `TODO`.

### 3.2 Regla de corte para archivos grandes

Los archivos enormes (`worksheet.c` 11,837 líneas; `chart.c` 7,051; `workbook.c` 2,913; `packager.c` 2,271; `styles.c` 1,454; `vml.c` 1,063; `drawing.c` 967) **nunca se portan en un lote**. Se cortan:

1. Por **responsabilidad funcional** (p. ej. en `worksheet.c`: modelo de filas/celdas, escritura de celdas, vistas, configuración de página, imágenes, tablas, validaciones, formato condicional, autofiltro).
2. En **archivos destino separados** para evitar que dos IAs editen el mismo archivo: `src/worksheet_model.blood`, `src/worksheet_write.blood`, `src/worksheet_xml.blood`, `src/worksheet_page.blood`, `src/worksheet_image.blood`, etc., todos `priv` dentro del namespace `bxlsxwriter`.
3. Cada sub-lote declara explícitamente qué structs/funciones **ya deben existir** (contratos de entrada) y cuáles **entrega** (contratos de salida). No redefine tipos de otro lote.

### 3.3 Definición de terminado (DoD) de todo lote

Un lote se considera terminado solo si cumple **todo**:

- [ ] Compila con `blood check`.
- [ ] Pasa linter con `blood lint`.
- [ ] Pasa pruebas con `blood test`.
- [ ] Porta la lógica C indicada (en líneas o funciones) **sin omitir casos de borde**; lo no aplicable se documenta en español.
- [ ] Lleva trazabilidad `(archivo.c: funcion)` en cada función portada.
- [ ] No añade `pub` fuera de `src/facade*.blood`.
- [ ] No añade dependencias a `package.blood`.
- [ ] Añade o amplía pruebas que cubren el comportamiento nuevo (equivalentes a las pruebas de `upstream/libxlsxwriter/test/unit/<modulo>` cuando existan).
- [ ] Actualiza **solo su fila** en `PORT_REGISTRY.md` (`[~]` o `[x]`) y añade una entrada en “Registro de cambios del portado” con el ID del lote, archivos tocados y pruebas añadidas.
- [ ] No deja `TODO`, `FIXME`, código muerto ni funciones vacías.
- [ ] El resumen final del lote enumera: qué se portó, qué archivos se tocaron, qué pruebas quedaron y qué contrato deja congelado para los lotes siguientes.

### 3.4 Ficha obligatoria por lote

Antes de ejecutar un lote, la IA debe tener (o redactar en su reporte) esta ficha completa. La cola de la sección 6 da la ficha base de cada lote; si falta un dato, se consulta el C original, no se adivina.

```text
ID:              F2-07
Objetivo:        Portar escritura de celdas numéricas, texto y fórmulas (worksheet.c 7263-7953)
Fuentes C:       upstream/libxlsxwriter/src/worksheet.c líneas X-Y; funciones A, B, C
Entradas:        contratos ya existentes (tipos de celda, formato, worksheet struct, xmlwriter)
Entregables:     src/worksheet_write.blood (funciones ...), pruebas en src/worksheet_write_tests.blood
Prohibido:       tocar workbook.c, cambiar firmas congeladas, añadir pub, modificar package.blood
Aceptación:      pruebas unitarias de X en verde + comparación XML de worksheet para celda numérica/texto/fórmula
Verificación:    blood check && blood lint && blood test
Registro:        fila de worksheet en PORT_REGISTRY.md + entrada de bitácora
```

### 3.5 Protocolo para contratos congelados

- Los tipos compartidos (`Cell`, `Row`, `WorksheetData`, `Format`, `XmlWriter`, `Packager`, códigos de error, ids opacos) se definen en lotes de la **Fase 0/1 temprana** y se documentan en `docs/CONTRATOS_NUCLEO.md` (creado por el lote F0-01).
- Un lote posterior **no cambia** un contrato congelado. Si necesita un campo o firma nueva:
  1. Se detiene y lo reporta como “cambio de contrato solicitado” con la justificación y el archivo C que lo respalda.
  2. El cambio se aprueba/ejecuta como **lote de contrato** independiente (un solo commit lógico pequeño) que agrega el campo/firma y sus pruebas.
  3. Luego continúa el lote original en una nueva sesión.
- Los lotes que pueden ejecutarse en paralelo tienen **archivos destino disjuntos**. Si dos lotes comparten archivo, se ejecutan en serie.

### 3.6 Plantilla de instrucción para IA pequeña (esfuerzo medio)

```text
Trabaja SOLO en el lote <ID> del plan PLAN_MIGRACION.md.
Lee únicamente: AGENTS.md, PLAN_MIGRACION.md (sección del lote), tu ficha,
PORT_REGISTRY.md y los archivos C de las líneas indicadas. Si necesitas otro
archivo, primero justifícalo y limítate a consultarlo, sin modificarlo.

No cambies contratos congelados. No añadas `pub` en el núcleo. No añadas
dependencias. No refactorices nada ajeno al lote. No dejes TODO ni stubs.

Implementa, añade pruebas, ejecuta:
  blood check && blood lint && blood test
Actualiza PORT_REGISTRY.md (tu fila y bitácora) y termina con un informe
breve: funciones portadas, archivos tocados, pruebas y contrato entregado.
Si el lote no cabe o requiere cambio de contrato, DETENTE y repórtalo en vez
de inventar una solución.
```

Consulta en cada sesión: `blood guide language`, `blood guide ownership`, `blood guide bytes`, `blood guide effects`, `blood guide testing`, `blood guide style` según lo que necesite el lote (no hace falta leer todo el manual de una vez).

---

## 4. Arquitectura y propiedad de archivos

### 4.1 Capas

```text
Usuario → src/facade*.blood (pub, ergonómica)
              │ llamadas internas `priv`
              ▼
Núcleo XLSX en src/*.blood (priv)
  1) Base: types, error, consts, utility, xmlwriter, zip/packager, shared_strings
  2) Documento: workbook, worksheet_*, format, styles, theme, rels, content_types,
     core, app, custom
  3) Enriquecido: table, drawing, comment, vml, chart_*, chartsheet, metadata, rich_value*
```

### 4.2 Archivos destino y propietario del lote

| Fuente C (`upstream/src/`) | Destino Blood (`src/`) | Lotes que lo tocan |
|---|---|---|
| `include/xlsxwriter/common.h` | `types.blood`, `error.blood`, `consts.blood` | F0-01 |
| `src/utility.c` | `utility.blood`, `utility_date.blood` | F0-02, F0-03 |
| `third_party/md5/md5.c` | `md5.blood` | F0-04 |
| `src/xmlwriter.c` | `xmlwriter.blood` | F0-05 |
| `src/packager.c` (ZIP) | `zip_writer.blood` | F0-06a, F0-06b |
| `src/packager.c` (paquete OOXML) | `package_ooxml.blood` | F2-10, F3-12 |
| `src/hash_table.c` | reemplazo por `Map<K, V>` (sin archivo o `hash_map.blood` si el bench lo exige) | F0-07 |
| `src/shared_strings.c` | `shared_strings.blood` | F0-08 |
| `src/format.c` | `format.blood` | F1-03 |
| `src/styles.c` | `styles.blood` | F1-04a, F1-04b |
| `src/theme.c` | `theme.blood` | F1-05a |
| `src/relationships.c` | `relationships.blood` | F1-05b |
| `src/content_types.c` | `content_types.blood` | F1-05c |
| `src/core.c` | `core.blood` | F1-06a |
| `src/app.c` | `app.blood` | F1-06b |
| `src/custom.c` | `custom.blood` | F1-06c |
| `src/workbook.c` | `workbook.blood` | F2-01..F2-05 |
| `src/worksheet.c` | `worksheet_model.blood`, `worksheet_write.blood`, `worksheet_xml.blood`, `worksheet_page.blood`, `worksheet_image.blood`, `worksheet_table.blood`, `worksheet_validation.blood`, `worksheet_autofilter.blood`, `worksheet_comment.blood` | F2-06..F2-17, F3-02..F3-06 |
| `src/table.c` | `table.blood` | F3-01 |
| `src/drawing.c` | `drawing.blood` | F3-07 |
| `src/comment.c` | `comment.blood` | F3-08 |
| `src/vml.c` | `vml.blood` | F3-09 |
| `src/chart.c` | `chart_model.blood`, `chart_write.blood`, `chart_types.blood`, `chart_axes.blood`, `chart_series.blood`, `chart_assemble.blood` | F3-10..F3-21 |
| `src/chartsheet.c` | `chartsheet.blood` | F3-22 |
| `src/metadata.c` | `metadata.blood` | F3-23a |
| `src/rich_value*.c` | `rich_value.blood` (y variantes) | F3-23b |
| Fachada | `facade.blood`, `facade_format.blood`, `facade_table.blood`, `facade_chart.blood`, `facade_tests.blood` | F4-01..F4-08 |

> Regla de conflicto: un lote solo crea/edita los archivos de su fila. Las pruebas internas viven en `<modulo>_tests.blood` o en un bloque `test` al final del mismo archivo del lote (elegir una convención y mantenerla; preferible archivo `_tests.blood` separado para archivos grandes).

---

## 5. Estrategia de pruebas y verificación

1. **Pruebas unitarias internas** (`blood test`): una por función/flujo lógico portado, replicando casos de `upstream/libxlsxwriter/test/unit/<modulo>/`.
2. **Comparador dorado de `.xlsx`** (lote F0-09): script Python del repo (`scripts/compare_xlsx.py`) inspirado en `test/functional/helper_functions.py`, que:
   - abre el `.xlsx` generado y el dorado en `upstream/.../xlsx_files/<nombre>.xlsx`;
   - compara la lista de miembros ZIP y cada XML como lista de elementos (ignorando orden de relaciones donde el helper original lo hace);
   - imprime diferencias legibles.
   También se valida el ZIP con `unzip -t`/`zipfile`.
3. **Pruebas funcionales Blood**: a medida que cada módulo queda listo, se porta la prueba funcional C equivalente a un `test` Blood (o ejemplo ejecutable) y se compara contra su `.xlsx` dorado. Nunca se espera al final para probar el empaquetado.
4. **Pruebas de fachada** (`src/facade_tests.blood`): API pública ± comparación dorada de un libro simple, y una prueba de encapsulación (script `scripts/check_public_api.sh` o búsqueda de `pub` fuera de `facade*.blood`).
5. **Benchmarks** (`bench/run_compare.py`): al cerrar la Fase 4, medir los 5 modos y optimizar por lotes separados (Fase 5).
6. **Cada lote** actualiza `PORT_REGISTRY.md`; el estado `[x]` solo se marca cuando `blood check && blood lint && blood test` está en verde.

---

## 6. Cola de lotes (orden recomendado)

Cada fila es un lote asignable a una IA pequeña. `Dep.` = lotes que deben estar `[x]` antes de empezar. El tamaño es orientativo en líneas C de origen. Las líneas exactas se verifican con el archivo C al abrir el lote.

### Fase 0 — Fundaciones, contratos y empaquetado ZIP

| ID | Objetivo | Fuente C (`src/` salvo indicación) | Destino | Tamaño | Dep. |
|---|---|---|---|---:|---|
| F0-01 | Tipos base, ids opacos, enums, errores `lxw_error` ↔ `XlsxError`, constantes OOXML; crear `docs/CONTRATOS_NUCLEO.md` | `include/xlsxwriter/common.h` | `types.blood`, `error.blood`, `consts.blood` | ~300 | — |
| F0-02 | Coordenadas A1 ↔ (fila,col), rangos, nombres de columna, helpers de cadena UTF-8, `lxw_strerror` | `utility.c` 62-335, 540-685 | `utility.blood` | ~400 | F0-01 |
| F0-03 | Fechas/horas Excel, seriales, `unixtime`, versión, hash de contraseña | `utility.c` 337-540, 722-814 | `utility_date.blood` | ~300 | F0-01 |
| F0-04 | MD5 puro en Blood (sin C) | `third_party/md5/md5.c` | `md5.blood` | ~250 | F0-01 |
| F0-05 | Escritor XML en streaming sobre `Bytes`: declaración, etiquetas, atributos, escape/minimización, control de formato | `xmlwriter.c` | `xmlwriter.blood` | 449 | F0-01 |
| F0-06a | Núcleo ZIP en memoria: CRC32, cabeceras locales, directorio central, ZIP32/ZIP64, compresión con `std.compress.deflate` | `packager.c` 1-260 y helpers ZIP + `third_party/minizip` | `zip_writer.blood` | ~500 | F0-04, F0-05 |
| F0-06b | Validación y cierre ZIP: `unzip -t`, modos almacenado/deflate, entradas grandes, pruebas de corrupción | `packager.c` 228-320 | `zip_writer.blood` | ~300 | F0-06a |
| F0-07 | Decidir y encapsular tabla hash: sustituir `hash_table.c` por `Map<K,V>` con API mínima si se necesita | `hash_table.c` | `hash_map.blood` o descarte documentado | 224 | F0-01 |
| F0-08 | Tabla de cadenas compartidas (`sst`), deduplicación e índices | `shared_strings.c` | `shared_strings.blood` | 279 | F0-01, F0-07 |
| F0-09 | Harness de comparación dorada (`scripts/compare_xlsx.py`) + smoke de ZIP/XML contra un `.xlsx` dorado | `test/functional/helper_functions.py` | `scripts/compare_xlsx.py` | ~250 | F0-06b |
| F0-10 | Revisión de cierre de Fase 0: encapsulación `priv`, contratos documentados, todos los tests verdes | — | `docs/CONTRATOS_NUCLEO.md` | — | F0-01..F0-09 |

### Fase 1 — Documento base (estilos y partes fijas del paquete)

| ID | Objetivo | Fuente C | Destino | Tamaño | Dep. |
|---|---|---|---|---:|---|
| F1-01 | `Format`: propiedades de formato de celda, defaults, hash/igualdad, copia | `format.c` 1-450 | `format.blood` | ~450 | F0-01 |
| F1-02 | `Format` API restante + validación de número/color/borde | `format.c` 450-832 | `format.blood` | ~380 | F1-01 |
| F1-03 | `styles.xml`: fuentes, rellenos, bordes, `cellXfs`, `numFmts` | `styles.c` 1-700 | `styles.blood` | ~700 → dividir en F1-03a/b si excede 600 | F1-02 |
| F1-04a | `styles.xml`: `dxfs`, estilos de tabla, fragmentos rich font, `assemble_xml_file` | `styles.c` 700-1454 | `styles.blood` | ~750 → F1-04a/b | F1-03 |
| F1-04b | `theme1.xml` (bloque XML base) | `theme.c` | `theme.blood` | 349 | F0-05 |
| F1-05a | Relaciones del paquete y hojas (`.rels`) | `relationships.c` | `relationships.blood` | 269 | F0-05 |
| F1-05b | `[Content_Types].xml` | `content_types.c` | `content_types.blood` | 413 | F0-05 |
| F1-05c | `docProps/core.xml` | `core.c` | `core.blood` | 294 | F0-05 |
| F1-05d | `docProps/app.xml` | `app.c` | `app.blood` | 447 | F0-05 |
| F1-05e | `docProps/custom.xml` | `custom.c` | `custom.blood` | 225 | F0-05 |
| F1-06 | Pruebas unitarias + comparación XML de todas las partes fijas frente a unit tests de upstream | `test/unit/{styles,theme,relationships,content_types,core,app,custom}` | tests | — | F1-03..F1-05e |

### Fase 2 — Libro y hoja (núcleo funcional)

`worksheet.c` es el archivo crítico. Se parte en lotes de ≤ 600 líneas y archivos destino separados. Antes de F2-06, el lote F2-00 congela los structs `Cell`, `Row`, `WorksheetData` y sus helpers mínimos.

| ID | Objetivo | Fuente C | Destino | Tamaño | Dep. |
|---|---|---|---|---:|---|
| F2-00 | Contrato de modelo de hoja: `Cell`, `CellValue`, `Row`, `WorksheetData`, dimensiones, constantes; documentar en `CONTRATOS_NUCLEO.md` | `worksheet.h` structs + `worksheet.c` 1-96 | `worksheet_model.blood` | ~250 | F0-01 |
| F2-01 | `Workbook`: struct, creación/liberación, agregar hoja, nombres/ids de hojas, búsqueda y orden | `workbook.c` 1-450 | `workbook.blood` | ~450 | F0-01 |
| F2-02 | `Workbook`: formatos, caché/default xf indices, nombres definidos | `workbook.c` 450-1100 | `workbook.blood` | ~600 | F2-01, F1-02 |
| F2-03 | `Workbook`: propiedades, opciones, protección, hojas de gráfico (modelo), `workbook.xml` assemble | `workbook.c` 1100-1804 | `workbook.blood` | ~700 → dividir F2-03a/b | F2-02 |
| F2-04 | `Workbook`: API pública restante (`workbook_add_*`, `workbook_define_name`, `workbook_set_*`, cierre) | `workbook.c` 1804-2913 | `workbook.blood` | ~1100 → F2-04a/b/c | F2-03 |
| F2-05 | `worksheet_model`: new/free, filas/celdas, inserción, comparadores, dimensiones | `worksheet.c` 97-840 | `worksheet_model.blood` | ~740 → F2-05a/b | F2-00 |
| F2-06 | `worksheet_model`: helpers de celda (`_new_*_cell`), `_get_row_list`, `_get_row`, `_insert_*`, `_check_dimensions` | `worksheet.c` 840-1350 | `worksheet_model.blood` | ~510 | F2-05 |
| F2-07 | `worksheet_write`: celdas número, texto, inline string, fórmula, booleano, error, blank, hyperlink, comentario (inserción) | `worksheet.c` 7263-7953 (API pública de escritura, agrupar por bloques de ~500) | `worksheet_write.blood` | ~700 → F2-07a/b | F2-06, F0-08 |
| F2-08 | `worksheet_write`: `write_row`/`write_column`/tablas de datos, `merge_range`, `write_url`, rich strings, fórmulas matriciales | `worksheet.c` correspondiente a API pública 7953-9294+ | `worksheet_write.blood` | ~900 → F2-08a/b/c | F2-07 |
| F2-09 | `worksheet_write`: formato de filas/columnas, anchos/altos, default row/col, ocultar/agrupar, protección | `worksheet.c` API de `set_row`/`set_column`/`protect` | `worksheet_model.blood` / `worksheet_write.blood` | ~600 | F2-06 |
| F2-10 | `worksheet_xml`: declaración, `<worksheet>`, dimensión, vista, formato de hoja, datos de filas/celdas, optimizado (`constant_memory`) | `worksheet.c` 2059-2850, 2792-2850, 4387-5316 | `worksheet_xml.blood` | ~1100 → F2-10a/b/c | F2-08 |
| F2-11 | `worksheet_xml`: paneles, selección, vistas, configuración de página, márgenes, impresión, header/footer | `worksheet.c` 2137-2800, 4857-5316, 5733-6200 | `worksheet_xml.blood` / `worksheet_page.blood` | ~1200 → F2-11a/b/c | F2-10 |
| F2-12 | `worksheet_xml`: celdas combinadas, tamaños de columna/fila, protección, tab color, sheetPr | `worksheet.c` 5316-5733, 6200-7262 | `worksheet_xml.blood` | ~1200 → F2-12a/b | F2-11 |
| F2-13 | `worksheet_xml`: hipervínculos, relaciones de dibujo/VML, autofiltro, validaciones, formato condicional (escritura XML) | `worksheet.c` 5885-7262 y helpers asociados | `worksheet_validation.blood`, `worksheet_autofilter.blood` | ~1200 → F2-13a/b/c | F2-12 |
| F2-14 | `worksheet_xml`: `assemble_xml_file` y orden exacto de elementos | `worksheet.c` 7855-11837 | `worksheet_xml.blood` | ~800 → F2-14a/b | F2-13 |
| F2-15 | `package_ooxml`: empaquetado de libro y hoja (`content types`, rels, workbook, styles, shared strings) + prueba dorada `simple01`/`simple02` | `packager.c` 174-2271 (partes libro/hoja) | `package_ooxml.blood` | ~700 → F2-15a/b | F2-04, F2-14, F1-06 |
| F2-16 | Cierre funcional Fase 2: portar funcionales simples (`simple*`) y comparar `.xlsx` dorados | `test/functional/src/test_simple*.c` | pruebas | — | F2-15 |

### Fase 3 — Elementos enriquecidos

| ID | Objetivo | Fuente C | Destino | Tamaño | Dep. |
|---|---|---|---|---:|---|
| F3-01 | `table.c`: modelo de tabla y columnas, validaciones/nombres | `table.c` 1-150 | `table.blood` | ~150 | F2-00 |
| F3-02 | `table.c`: escritura XML y totales/fórmulas | `table.c` 150-305 | `table.blood` | ~155 | F3-01 |
| F3-03 | `worksheet_table`: integración de tablas en la hoja (`prepare_tables`, `_write_table_column_data`) | `worksheet.c` 1570-2050, 3925-3974 | `worksheet_table.blood` | ~500 | F3-02, F2-14 |
| F3-04 | `worksheet_image`: decodificación de propiedades PNG/JPEG/BMP/GIF y posicionamiento en EMUs/píxeles | `worksheet.c` 2853-3364, 3975-4386 | `worksheet_image.blood` | ~900 → F3-04a/b | F2-14 |
| F3-05 | `worksheet_image`: `prepare_image`, header image, background, relaciones de dibujo | `worksheet.c` 3365-3760 | `worksheet_image.blood` | ~400 | F3-04, F3-07 |
| F3-06 | `drawing.c`: modelo de objetos de dibujo, relaciones, `drawing*.xml` | `drawing.c` 1-500 / 500-967 | `drawing.blood` | ~900 → F3-06a/b | F2-14 |
| F3-07 | `comment.c`: modelo y XML de comentarios | `comment.c` | `comment.blood` | 444 | F2-14 |
| F3-08 | `vml.c`: modelo VML y objetos (comentarios, botones) | `vml.c` 1-550 | `vml.blood` | ~550 | F2-14 |
| F3-09 | `vml.c`: XML VML (`assemble_xml_file`) y relaciones | `vml.c` 550-1063 | `vml.blood` | ~510 | F3-08 |
| F3-10 | `worksheet_comment`: comentarios/botones en hoja, `prepare_vml_objects`, `_get_comment_params`/`_get_button_params` | `worksheet.c` 3120-3334, 3335-3924 | `worksheet_comment.blood` | ~800 → F3-10a/b | F3-07, F3-09 |
| F3-11 | `chart_model`: tipos de gráfico, `lxw_chart_new/free`, defaults de ejes/series | `chart.c` 1-620, 5250-6168 | `chart_model.blood` | ~900 → F3-11a/b | F2-00 |
| F3-12 | `chart_series`: API de series, rangos, cachés de datos, nombres | `chart.c` 6168-7051 | `chart_series.blood` | ~883 → F3-12a/b | F3-11 |
| F3-13 | `chart_axes`: API de ejes, títulos, formato de número, escalas | `chart.c` API de `lxw_chart_axis_*` | `chart_axes.blood` | ~700 → F3-13a/b | F3-11 |
| F3-14 | `chart_write`: primitivas XML de gráficos (fuentes, líneas, rellenos, patrones, títulos, leyendas) | `chart.c` 620-2100 | `chart_write.blood` | ~1500 → F3-14a/b/c | F3-11 |
| F3-15 | `chart_write`: series, puntos, etiquetas de datos, ejes, cachés numéricas/string | `chart.c` 2100-3300 | `chart_write.blood` | ~1200 → F3-15a/b | F3-14 |
| F3-16 | `chart_types`: barras/columnas/línea/área/dispersión/radar | `chart.c` 3300-4400 | `chart_types.blood` | ~1100 → F3-16a/b | F3-15 |
| F3-17 | `chart_types`: pastel/dona + variantes y `assemble_xml_file` | `chart.c` 4400-5250 | `chart_types.blood` | ~850 → F3-17a/b | F3-16 |
| F3-18 | `worksheet_chart`: `prepare_chart`, inserción de gráficos en hoja, relaciones | `worksheet.c` 3662-3760 + API `insert_chart` | `worksheet_image.blood` o `worksheet_xml.blood` | ~350 | F3-17, F2-14 |
| F3-19 | `chartsheet.c`: modelo y XML de hoja de gráfico | `chartsheet.c` | `chartsheet.blood` | 519 | F3-17, F2-14 |
| F3-20 | `metadata.c` + `rich_value*.c`: metadata y rich values (4 archivos pequeños) | `metadata.c`, `rich_value*.c` | `metadata.blood`, `rich_value.blood` | ~1130 → F3-20a/b/c | F2-14 |
| F3-21 | `package_ooxml`: empaquetado de tablas, dibujos, comentarios, VML, gráficos, chartsheets, metadata y rich values | `packager.c` (resto) | `package_ooxml.blood` | ~900 → F3-21a/b/c | F3-01..F3-20 |
| F3-22 | Pruebas funcionales de Fase 3: tablas, imágenes, comentarios, VML, gráficos, chartsheets, rich values contra dorados | `test/functional/src/test_{table,image,comment,button,chart_*,chartsheet,metadata,rich_value}*.c` | pruebas | — | F3-21 |

### Fase 4 — Fachada pública amigable

La fachada se puede iniciar en paralelo con Fase 3 una vez cerrada F2-15 para el camino básico (libro + hoja + celdas + estilos + guardar). Cada lote de fachada trabaja en su propio archivo `facade_*.blood` y en `facade_tests.blood` (editar pruebas de forma aditiva y sin reordenar las existentes).

| ID | Objetivo | Destino | Dep. |
|---|---|---|---|
| F4-01 | Contrato de fachada: `Workbook`, `Worksheet`/`SheetId`, `XlsxError`, manejo de errores idiomático (`blood guide effects`), agregar hojas, guardar a archivo y a `Bytes` | `facade.blood` | F2-15 |
| F4-02 | `FormatSpec` fluido: fuente, negrita/cursiva/subrayado, colores, alineación, bordes, relleno, formatos numéricos, ancho, rotación; `wb.add_format` | `facade_format.blood` | F4-01, F1-02 |
| F4-03 | Escritura amigable de celdas: `write_str/number/boolean/formula/datetime/blank/url/rich_str`, variantes A1 (`write_str_a1`, etc.), filas/columnas por lotes | `facade.blood` | F4-01, F2-08 |
| F4-04 | Rangos, combinaciones, columnas/filas (ancho/alto/ocultar), paneles congelados/divididos, autofiltro, configuración de página/impresión/header/footer | `facade.blood` | F4-03, F2-11..F2-13 |
| F4-05 | Validación de datos, formato condicional, tablas (`TableSpec`, `TableColumn`), nombres definidos, comentarios, imágenes, botones | `facade_table.blood` | F4-04, F3-03, F3-05, F3-07, F3-10 |
| F4-06 | Gráficos amigables (`ChartSpec`, `ChartSeries`, `ChartAxis`, tipos), inserción en hoja y chartsheets | `facade_chart.blood` | F4-04, F3-17, F3-19 |
| F4-07 | Propiedades del libro (`wb.set_properties`, metadatos, protección, opciones de cálculo), cierre de huecos de API | `facade.blood` | F4-06, F2-04 |
| F4-08 | Ejemplos compilables en `examples/`, documentación de API en español, pruebas de encapsulación y comparación dorada de libros de ejemplo | `examples/*`, `facade_tests.blood` | F4-07 |

### Fase 5 — Rendimiento y cierre

| ID | Objetivo | Dep. |
|---|---|---|
| F5-01 | Ejecutar `bench/run_compare.py` y registrar resultados en `README.md` | F4-08 |
| F5-02 | Optimizar puntos calientes en lotes separados (celdas contiguas, escape XML, deflate, shared strings, estilos) sin alterar la API ni la salida OOXML | F5-01 |
| F5-03 | Cobertura funcional: revisar los 86 grupos de `test/functional`, marcar excepciones justificadas y cerrar brechas | F4-08 |
| F5-04 | Auditoría final: `priv` del núcleo, `pub` solo en fachada, `deps: []`, documentación en español, `PORT_REGISTRY.md` completo y benchmarks superando a C o con plan de mejora | F5-02, F5-03 |

---

## 7. Diseño de la API pública amigable (`src/facade*.blood`)

### 7.1 Principios

- **Nada de nombres ni punteros de C.** No hay `lxw_*`, `NULL`, ni paso de structs internos.
- **Handles opacos `Copy`** (`SheetId`, `FormatId`, `ChartId`, `TableId`) o referencias controladas por el documento; nunca exponer structs del núcleo en firmas `pub`.
- **Configuración con builders fluidos** (`FormatSpec`, `ChartSpec`, `SeriesSpec`, `TableSpec`, `ValidationSpec`, `CondFormatSpec`, `PageSetupSpec`) que se pueden reutilizar y componer.
- **Coordenadas cómodas**: `(fila, col)` base 0 como en C y además variantes `_a1("A1")` para rangos y celdas, con validación de límites (`1,048,576 × 16,384`).
- **Errores explícitos y legibles** en español mediante `XlsxError` (con `Display`/mensaje amigable), usando el mecanismo idiomático de errores de Blood que se valide en F4-01 (`fails`/`try`, según `blood guide effects`). Nada de códigos numéricos `lxw_error`.
- **Guardado simple**: `wb.save("libro.xlsx")`, `wb.save_to_bytes()`; sin archivos temporales en disco.
- **Documentación y ejemplos** en español; cada método público con docstring y un ejemplo mínimo compilable.

### 7.2 Boceto de uso deseado

```blood
let wb = Workbook.new().constant_memory(true)

let ventas = wb.add_worksheet("Ventas")
let titulo = wb.add_format(FormatSpec.new().bold().font_size(14).bg(Color.hex("#DDEBF7")))
let moneda = wb.add_format(FormatSpec.new().num_format("#,##0.00"))

ventas.write_str_a1("A1", "Producto", titulo)
ventas.write_str_a1("A2", "Café")
ventas.write_number_a1("B2", 1250.5, moneda)
ventas.write_formula_a1("B3", "=SUM(B2:B2)", moneda)
ventas.set_column_width(0, 24.0)
ventas.freeze_panes(1, 0)
ventas.autofilter("A1:B3")

let grafico = wb.add_chart(ChartSpec.bar().title("Ventas"))
grafico.add_series(SeriesSpec.new()
    .categories("=Ventas!$A$2:$A$2")
    .values("=Ventas!$B$2:$B$2"))
ventas.insert_chart("D2", grafico)

wb.save("ventas.xlsx")
```

> El boceto es la **meta de ergonomía**; los nombres exactos y la forma de propagar errores se fijan en el lote F4-01 y se documentan en `docs/CONTRATOS_NUCLEO.md`/docstrings. No se implementa hasta que el núcleo básico esté en verde.

### 7.3 Mapeo C → fachada

| API C (`libxlsxwriter`) | Fachada amigable propuesta |
|---|---|
| `workbook_new` / `workbook_close` | `Workbook.new()` / `wb.save(ruta)` / `wb.save_to_bytes()` |
| `workbook_add_worksheet` | `wb.add_worksheet("Hoja1")` |
| `workbook_add_format` | `wb.add_format(FormatSpec...)` |
| `workbook_add_chart` | `wb.add_chart(ChartSpec...)` |
| `workbook_define_name` | `wb.define_name("Total", "=Hoja1!$B$2")` |
| `worksheet_write_string/number/...` | `ws.write_str/number/boolean/formula/datetime/blank/url/rich_str` (+ `_a1`) |
| `worksheet_merge_range` | `ws.merge("A1:C1", valor, formato)` |
| `worksheet_set_column` / `set_row` | `ws.set_column_width`, `ws.set_column_format`, `ws.set_row_height`, `ws.hide_row/column` |
| `worksheet_freeze_panes` / `split_panes` | `ws.freeze_panes(filas, columnas)` / `ws.split_panes(x, y)` |
| `worksheet_autofilter` | `ws.autofilter("A1:D20")` |
| `worksheet_data_validation_range` | `ws.add_validation("A2:A100", ValidationSpec.list([...]))` |
| `worksheet_conditional_format_range` | `ws.add_conditional_format("B2:B100", CondFormatSpec.cell_gt(100, fmt))` |
| `worksheet_add_table` | `ws.add_table("A1:D10", TableSpec.new().column(...))` |
| `worksheet_insert_image` / `insert_chart` | `ws.insert_image("E2", "logo.png")` / `ws.insert_chart("G2", grafico)` |
| `worksheet_write_comment` | `ws.write_comment("A1", "Nota", CommentSpec...)` |
| `worksheet_set_landscape` / `print_area` / `header` | `ws.page_setup(PageSetupSpec.landscape().print_area("A1:D50"))` |
| `worksheet_write_url` | `ws.write_url("A1", "https://...")` |
| `chartsheet` | `wb.add_chartsheet("Gráfico")` |

### 7.4 Regla de evolución de la fachada

- La fachada **no duplica lógica pesada**: traduce specs a llamadas del núcleo privado y cachea formatos/cadenas en el documento.
- Cada archivo `facade_*.blood` es dueño de su superficie; las pruebas de fachada se añaden de forma **aditiva** para evitar conflictos entre lotes.
- Si un lote de fachada detecta que el núcleo no expone una operación necesaria, **no** la implementa dentro de la fachada ni hace `pub` el núcleo: solicita un lote de contrato/núcleo nuevo y lo registra en `PORT_REGISTRY.md`.

---

## 8. Gestión del progreso y de conflictos

- **Fuente de verdad del estado:** `PORT_REGISTRY.md`. Al terminar un lote se actualiza la fila del módulo y la bitácora con: `ID`, fecha, archivos, funciones C cubiertas y pruebas añadidas.
- **Estados:** `[ ]` pendiente, `[~]` en progreso (solo si un lote quedó bloqueado por contrato y hay reporte), `[x]` portado y verde, `[★]` optimizado con benchmark.
- **Un lote, un reporte:** el reporte final debe permitir a otro agente continuar sin leer el código: qué contratos quedaron disponibles y qué lote sigue.
- **Paralelismo seguro:** solo entre lotes sin archivos destino compartidos y con todas sus dependencias `[x]`. Orden recomendado de despacho inicial: `F0-01` → `F0-02/F0-03/F0-04/F0-05` en paralelo → `F0-06a` → `F0-06b/F0-08/F0-09` → cierre F0.
- **Bloqueos:** si un lote no cabe en 500–600 líneas o exige cambiar un contrato, se detiene y se crea/usa un lote de contrato; no se improvisa.

---

## 9. Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| Los archivos enormes generan lotes imposibles para IA media | División por responsabilidad en archivos `worksheet_*`/`chart_*` y regla estricta de ≤ 600 líneas C por lote |
| Dos lotes editan el mismo archivo y se pisan | Mapa de propiedad de archivos (sección 4.2) y cola serial cuando compartan destino |
| Cambios de interfaz tardíos rompen lotes anteriores | Contratos congelados en F0/F1, documentados en `docs/CONTRATOS_NUCLEO.md`; cambios solo por lote de contrato |
| Diferencias sutiles de OOXML (orden de elementos, atributos, floats, docProps, ZIP) | Comparación dorada contra los 757 `.xlsx` de upstream desde F0-09; pruebas funcionales por módulo |
| Intentar portar gráficos (7,051 líneas) de una vez | 11 lotes `chart_*` independientes con dependencias explícitas |
| Reintroducir dependencias C/ZIP/XML | `package.blood` con `deps: []`; revisión en cada DoD y auditoría final F5-04 |
| Exposición accidental del núcleo como API pública | Solo `facade*.blood` puede tener `pub`; prueba/script de encapsulación en F4-08 |
| Regresión de rendimiento por abstracciones | `Vec`/`Bytes` directos desde el inicio; benchmarks en F1 cierre, F4 y Fase 5 |
| IA pequeña se pierde leyendo demasiado contexto | Ficha cerrada por lote, lista exacta de archivos a leer y plantilla de instrucción (sección 3.6) |

---

## 10. Primeros 10 lotes listos para despachar

1. `F0-01` — tipos, errores, constantes y documento de contratos.
2. `F0-02` — utilidades de coordenadas y cadenas.
3. `F0-03` — utilidades de fechas y hash de contraseña.
4. `F0-04` — MD5 puro.
5. `F0-05` — `xmlwriter`.
6. `F0-06a` — ZIP en memoria (CRC32, cabeceras, deflate).
7. `F0-06b` — validación/cierre ZIP y casos ZIP64.
8. `F0-07` — decisión `hash_table` vs `Map`.
9. `F0-08` — `shared_strings`.
10. `F0-09` — comparador dorado de `.xlsx`.

Al completar estos 10 lotes (Fase 0), el proyecto debe poder crear un ZIP válido con XML bien formado y tener los contratos congelados para que las fases 1 y 2 avancen en paralelo sin conflictos.
