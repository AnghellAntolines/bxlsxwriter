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
| `strings` | 5,000 × 10 | 0 | 97.18 ms | 82.76 ms | 1.17x |
| `strings` | 5,000 × 10 | 1 | 50.02 ms | 71.11 ms | 0.70x |
| `numbers` | 5,000 × 10 | 0 | 59.88 ms | 50.77 ms | 1.18x |
| `numbers` | 5,000 × 10 | 1 | 57.15 ms | 53.27 ms | 1.07x |
| `formulas` | 5,000 × 10 | 0 | 62.87 ms | 52.53 ms | 1.20x |
| `formulas` | 5,000 × 10 | 1 | 52.70 ms | 49.65 ms | 1.06x |
| `styles` | 5,000 × 10 | 0 | 71.57 ms | 51.67 ms | 1.39x |
| `styles` | 5,000 × 10 | 1 | 66.31 ms | 55.70 ms | 1.19x |
| `mixed` | 5,000 × 10 | 0 | 77.98 ms | 63.25 ms | 1.23x |
| `mixed` | 5,000 × 10 | 1 | 57.42 ms | 60.15 ms | 0.95x |

*Mediana de 3 corridas intercaladas en la máquina de auditoría (ver
[`docs/AUDITORIA_PORT.md`](docs/AUDITORIA_PORT.md)). Pendiente de Fase 5:
optimizar `strings`/`mixed` en modo `constant_memory`.*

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
