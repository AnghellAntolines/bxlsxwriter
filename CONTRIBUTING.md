# Guía de colaboración (`bxlsxwriter`)

¡Gracias por tu interés en contribuir a `bxlsxwriter`! Esta guía explica cómo preparar el entorno, cómo está organizado el proyecto y qué convenciones seguimos para lograr un port completo de `libxlsxwriter` (`v1.2.5`) en Blood puro que sea más rápido que C y ofrezca una API amigable.

---

## 1. Preparar el entorno

### Requisitos

- **Obligatorios para compilar y usar el paquete:**
  - Toolchain de [Blood](https://github.com/anomalyco/blood) (`v0.0.30` o compatible).
  - **Clang 16+** (requerido por Blood para compilar ejecutables nativos).
- **Necesarios para el portado, pruebas de referencia y benchmarks:**
  - `git` (para clonar `libxlsxwriter` `v1.2.5` en `upstream/libxlsxwriter`).
  - Opcional para compilar el binario C de referencia en el benchmark (`bench/`): `cmake`, `gcc` y `zlib` (`zlib1g-dev`). `bxlsxwriter` es 100 % Blood puro y no usa bibliotecas C.

### Clonar y ejecutar las pruebas

```bash
cd bxlsxwriter

# Descarga libxlsxwriter v1.2.5 en upstream/libxlsxwriter (ignorado por git)
bash scripts/setup_upstream.sh

# Comprobación de tipos/propiedad, linter y pruebas unitarias + integración
blood check
blood lint
blood test
```

---

## 2. Principios de diseño del repositorio

1. **Cero dependencias externas (`deps: []`):**
   - [package.blood](package.blood) debe permanecer sin dependencias externas.
   - Toda la lógica (escritura XML en streaming, empaquetado ZIP/Deflate, CRC32, MD5, shared strings, estilos, fórmulas, tablas, dibujos, VML y gráficos) se apoya únicamente en `std` de Blood (`std.bytes`, `Vec`, `Map`, `std.compress.deflate`, `std.sys.Fs`, etc.).
2. **Fachada amigable como única API pública (`pub`):**
   - Los archivos `src/facade*.blood` exportan **toda** la superficie `pub` del paquete.
   - Ninguna firma `pub` de la fachada debe exponer tipos internos del núcleo (`LxwWorkbook`, `LxwWorksheet`, `LxwFormat`, etc.); en su lugar usa handles opacos `Copy` (`SheetId`, `FormatId`, `ChartId`, `TableId`, etc.) o sesiones propietarias y errores `XlsxError`.
3. **Núcleo interno encapsulado (`priv`):**
   - `lib.blood` y los módulos internos en `src/*.blood` son privados (`priv`) dentro del `namespace bxlsxwriter`.
   - En los módulos internos, conserva entre paréntesis las referencias a los símbolos y archivos originales de `upstream/libxlsxwriter` (por ejemplo `(workbook.c: workbook_add_worksheet)`) para mantener trazabilidad 1:1.
4. **Registro de portado (`PORT_REGISTRY.md`):**
   - Cada módulo portado debe actualizar su estado, pruebas y notas de optimización en [PORT_REGISTRY.md](PORT_REGISTRY.md).
5. **Documentación completamente en español:**
   - Todos los docstrings (`///`), comentarios (`//`), ejemplos y guías deben redactarse en español claro.

---

## 3. Arquitectura en dos capas

```text
  Código del usuario / Aplicaciones Blood
                    │
                    ▼
  ┌──────────────────────────────────────────────────────┐
  │  Fachada pública (`src/facade*.blood`)               │
  │  • `Workbook` / `Worksheet` (API ergonómica)         │
  │  • `FormatSpec`, `ChartSpec`, `TableSpec`, estilos   │
  │  • Caché de formatos y cadenas en el documento       │
  │  • Traducción a `XlsxError` legible en español       │
  └──────────────────────────────────────────────────────┘
                    │  llamadas internas `core_*`
                    ▼
  ┌──────────────────────────────────────────────────────┐
  │  Núcleo XLSX privado (`lib.blood`, `src/*.blood`)    │
  │  • `xmlwriter`, `packager` (ZIP + Deflate + CRC32)   │
  │  • `workbook`, `worksheet`, `shared_strings`         │
  │  • `styles`, `format`, `theme`, `table`              │
  │  • `drawing`, `vml`, `comment`, `chart`, `chartsheet`│
  │  • `app`, `core`, `custom`, `metadata`, `rich_value*`│
  └──────────────────────────────────────────────────────┘
```

### Cómo mapear estructuras de C (`libxlsxwriter`) a Blood

En C, `libxlsxwriter` usa `STAILQ`/`RB_TREE` (macros de FreeBSD `queue.h`/`tree.h`) y punteros crudos (`lxw_worksheet *`, `lxw_format *`, `lxw_row *`, `lxw_cell *`). En Blood:
- Sustituir `STAILQ` por `Vec<T>` planos (mejor localidad de caché y cero asignaciones por nodo).
- Sustituir `RB_TREE` por `Map<K, V>` o `Vec<T>` ordenados / indexados según el patrón de acceso.
- Escribir XML directamente sobre `std.bytes.Bytes` predimensionados (`Bytes.with_capacity`) evitando formateos intermedios en heap.
