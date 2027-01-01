Este es un paquete en Blood (`package.blood` + archivos `.blood`).
Consulta `blood guide` para sintaxis y reglas del lenguaje, `blood guide std` para
firmas tipadas de la biblioteca estándar y `blood guide list` para ver todos los temas.
Ejecuta `blood check && blood lint && blood test` tras cada edición (ambos sincronizan el disco).

---

## REGLAS ESTRICTAS DEL PROYECTO (`bxlsxwriter`)

Estas reglas aplican a todas las contribuciones y modificaciones sobre este repositorio:

1. **Cero dependencias redundantes (independencia total):**
   - **NO** añadir dependencias externas que dupliquen lógica ya implementada en `upstream/libxlsxwriter` (ni wrappers C, ni librerías ZIP/XML de terceros).
   - `package.blood` debe mantenerse sin dependencias externas (`deps: []`), apoyándose únicamente en la biblioteca estándar `std` de Blood (`std.bytes`, `Vec`, `Map`, `std.compress.deflate`, `std.sys.Fs`, etc.).
   - Cualquier excepción requiere aprobación explícita del mantenedor antes de modificar `package.blood`.

2. **Portado directo desde `upstream/libxlsxwriter` con máximo rendimiento y transparencia:**
   - Tomar como base directa el código fuente en `upstream/libxlsxwriter/` (`v1.2.5`) y portarlo a Blood puro de forma limpia, fluida y transparente (sin capas de abstracción innecesarias ni envoltorios opacos).
   - Priorizar rendimiento para superar a `libxlsxwriter` en C:
     - Uso directo de `std.bytes.Bytes`, slices `[u8]` y buffers predimensionados (`Bytes.with_capacity`).
     - Cero copias innecesarias en escritura XML, escape de cadenas y empaquetado ZIP/Deflate.
     - Sustitución de listas enlazadas (`queue.h`) y árboles RB (`tree.h`) de C por `Vec<T>` planos e índices `u64` / `Map<K, V>` con localidad de caché.
   - Mantener actualizado `PORT_REGISTRY.md` cada vez que se porte, complete o verifique un módulo.

3. **Verificación obligatoria antes de enviar cambios:**
   - Comprobar siempre al terminar con:
     - `blood check && blood lint && blood test`

4. **Fachada amigable como única API pública y núcleo privado:**
   - La fachada (`src/facade*.blood`) es la **única superficie pública** (`pub`) de `bxlsxwriter`; toda funcionalidad de alto nivel va en `src/facade*.blood`, delegando en el núcleo interno sin duplicar lógica pesada.
   - El código portado de `libxlsxwriter` (`lib.blood` y `src/*.blood` que no son `facade*.blood`) es **privado/interno (`priv`)** como backend exclusivo de la fachada: no exportar sus símbolos como `pub`, no exponer tipos del núcleo en firmas `pub` de la fachada y no añadir marcas `Deprecated:`/`DEPRECATED`. Conservar sus tests internos en verde.
   - La fachada `src/facade*.blood` debe ofrecer una API ergonómica e idiomática en Blood (`Workbook`, `Worksheet`, `Format`, `Chart`, `Table`, `XlsxError`, etc.); añadir pruebas en `src/facade_tests.blood` y ejemplos compilables en `examples/`.
   - Toda la documentación del código (`///`, `//`) y guías debe mantenerse en español.
