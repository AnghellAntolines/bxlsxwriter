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
| `strings` | 5,000 × 10 | 0 | 110.89 ms | 38.14 ms | 2.91x |
| `strings` | 5,000 × 10 | 1 | 53.71 ms | 28.30 ms | 1.90x |
| `numbers` | 5,000 × 10 | 0 | 63.77 ms | 17.28 ms | 3.69x |
| `numbers` | 5,000 × 10 | 1 | 59.16 ms | 14.78 ms | 4.00x |
| `formulas` | 5,000 × 10 | 0 | 62.83 ms | 15.79 ms | 3.98x |
| `formulas` | 5,000 × 10 | 1 | 51.94 ms | 13.39 ms | 3.88x |
| `styles` | 5,000 × 10 | 0 | 77.67 ms | 18.25 ms | 4.26x |
| `styles` | 5,000 × 10 | 1 | 70.51 ms | 16.99 ms | 4.15x |
| `mixed` | 5,000 × 10 | 0 | 82.69 ms | 23.22 ms | 3.56x |
| `mixed` | 5,000 × 10 | 1 | 59.85 ms | 17.84 ms | 3.36x |

*Mediana de 7 corridas intercaladas en la máquina de auditoría (ver
[`docs/AUDITORIA_PORT.md`](docs/AUDITORIA_PORT.md)). Todas las modalidades
superan a `libxlsxwriter` en C, incluyendo `constant_memory`.*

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
