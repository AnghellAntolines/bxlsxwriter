# bxlsxwriter — Generación de Excel (.xlsx) en Blood puro

`bxlsxwriter` es un portado completo de `libxlsxwriter` (`v1.2.5`) a Blood puro (`deps: []`, solo la biblioteca estándar `std`), diseñado para ofrecer una librería XLSX nativa sin dependencias C, con **mayor rendimiento que C** y una **API pública amigable** (`src/facade*.blood`).

- **Fachada pública (`src/facade*.blood`)**: API ergonómica e idiomática en Blood (`Workbook`, `Worksheet`, `FormatSpec`, `ChartSpec`, `TableSpec`, `XlsxError`, etc.).
- **Núcleo interno privado (`lib.blood` + `src/*.blood`)**: portado 1:1 de `libxlsxwriter` `v1.2.5` encapsulado con `priv` y optimizado con buffers planos `std.bytes.Bytes`, `Vec<T>` contiguos y cero copias innecesarias.
- **Estado del portado**: consulta [PORT_REGISTRY.md](PORT_REGISTRY.md) para ver el progreso módulo a módulo.
- **Plan de migración por lotes**: consulta [PLAN_MIGRACION.md](PLAN_MIGRACION.md) para la estrategia de ejecución en lotes cortos y la cola de trabajo (F0–F5).

> **Contenido:** [Estado del portado](PORT_REGISTRY.md) · [Rendimiento vs. libxlsxwriter](#comparación-de-rendimiento-vs-libxlsxwriter-c) · [Instalación](#instalación-y-requisitos) · [Colaborar y Licencia](CONTRIBUTING.md)

## Comparación de rendimiento vs. `libxlsxwriter` (C)

La suite de benchmarks en `bench/` compara `libxlsxwriter` `v1.2.5` en C (`gcc -O3 -DNDEBUG` con `libxlsxwriter.a` en Release) frente a `bxlsxwriter` en Blood (`--release --opt 3`) ejecutados de forma intercalada aleatoria (`bench/run_compare.py`).

| Modo | Filas × Cols | `const_memory` | `libxlsxwriter` 1.2.5 (C `-O3`) | `bxlsxwriter` (Blood `--release --opt 3`) | Speedup (`C / Blood`) |
|---|---:|---:|---:|---:|---:|
| `strings` | 5,000 × 10 | 0 | 88.57 ms | 17.20 ms | 5.15x |
| `strings` | 5,000 × 10 | 1 | 45.45 ms | 11.95 ms | 3.80x |
| `numbers` | 5,000 × 10 | 0 | 52.47 ms | 8.39 ms | 6.25x |
| `numbers` | 5,000 × 10 | 1 | 48.19 ms | 6.47 ms | 7.44x |
| `formulas` | 5,000 × 10 | 0 | 51.20 ms | 7.91 ms | 6.47x |
| `formulas` | 5,000 × 10 | 1 | 45.69 ms | 6.05 ms | 7.55x |
| `styles` | 5,000 × 10 | 0 | 65.63 ms | 9.31 ms | 7.05x |
| `styles` | 5,000 × 10 | 1 | 59.86 ms | 7.45 ms | 8.04x |
| `mixed` | 5,000 × 10 | 0 | 68.37 ms | 11.71 ms | 5.84x |
| `mixed` | 5,000 × 10 | 1 | 50.16 ms | 8.20 ms | 6.12x |

*Mediana de 7 corridas intercaladas en la máquina de auditoría (ver
[`docs/AUDITORIA_PORT.md`](docs/AUDITORIA_PORT.md)). Todas las modalidades
superan a `libxlsxwriter` en C, incluyendo `constant_memory`.*

### Características adicionales

`bench/run_compare.py` también incluye modos de estrés para imágenes, comentarios,
hipervínculos, cadenas enriquecidas, formato condicional, validación de datos,
tablas y gráficos (`images`, `comments`, `urls`, `rich`, `conditional`,
`validation`, `tables`, `charts`). Mediana de 5 corridas intercaladas:

| Modo | `const_memory` | `libxlsxwriter` 1.2.5 (C `-O3`) | `bxlsxwriter` (Blood `--release --opt 3`) | Speedup (`C / Blood`) |
|---|---:|---:|---:|---:|
| `images` | 0 | 4.34 ms | 3.17 ms | 1.37x |
| `images` | 1 | 4.39 ms | 3.06 ms | 1.44x |
| `comments` | 0 | 63.37 ms | 20.09 ms | 3.15x |
| `comments` | 1 | 58.19 ms | 15.59 ms | 3.73x |
| `urls` | 0 | 29.61 ms | 12.23 ms | 2.42x |
| `urls` | 1 | 25.82 ms | 9.53 ms | 2.71x |
| `rich` | 0 | 100.30 ms | 10.38 ms | 9.66x |
| `rich` | 1 | 110.58 ms | 10.48 ms | 10.55x |
| `conditional` | 0 | 30.71 ms | 24.46 ms | 1.26x |
| `conditional` | 1 | 28.83 ms | 20.12 ms | 1.43x |
| `validation` | 0 | 19.75 ms | 6.21 ms | 3.18x |
| `validation` | 1 | 17.95 ms | 4.00 ms | 4.49x |
| `tables` | 0 | 4.09 ms | 0.95 ms | 4.31x |
| `charts` | 0 | 15.98 ms | 3.48 ms | 4.60x |
| `charts` | 1 | 6.45 ms | 1.17 ms | 5.53x |

Estado y hallazgos de la auditoría de paridad: [`docs/AUDITORIA_PORT.md`](docs/AUDITORIA_PORT.md).
Ejemplo de auditoría estática reproducible: `python3 scripts/audit_port.py`.
La fachada pública cubre la API de hojas, formatos, tablas, validación, formato
condicional, imágenes, comentarios, gráficos (ejes/series/leyendas/tendencias/
barras de error), VBA y utilidades; los 70 ejemplos oficiales de `libxlsxwriter`
están traducidos a Blood en `examples/`.

Para compilar y ejecutar los medidores localmente:

```bash
bash scripts/setup_upstream.sh
bash bench/build_bench.sh /tmp/opencode/bxlsxwriter-bench
python3 bench/run_compare.py /tmp/opencode/bxlsxwriter-bench 5000 10 7
# Características adicionales (imágenes, comentarios, URLs, rich strings, condicional, validación, tablas, gráficos)
python3 bench/run_compare.py /tmp/opencode/bxlsxwriter-bench 5000 10 5 images,comments,urls,rich,conditional,validation,tables,charts
```

*(Opcional: `upstream/libxlsxwriter` y `cmake`/`gcc`/`zlib` solo se requieren para compilar el binario C de referencia en `bench/`; `bxlsxwriter` no usa bibliotecas C ni externas.)*

## Instalación y requisitos

- **Blood** `v0.0.30` o compatible y **Clang 16+**.
- **Sin dependencias externas:** `bxlsxwriter` usa únicamente `std` (`deps: []`).

En local dentro de un workspace, enlázalo en `package.blood` con:

```blood
Dep {
    name: "bxlsxwriter",
    source: .Path { path: "../bxlsxwriter" },
    caps: [.Fs],
}
```

## Verificación

```bash
blood check && blood lint && blood test
```

## Licencia

Basado en `libxlsxwriter` (FreeBSD License). Consulta [LICENSE](LICENSE).
