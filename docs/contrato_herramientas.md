# 4. Contrato, comportamiento y trazabilidad de herramientas — TaskReporter MCP

> **Versión del documento:** 1.1
> **Estado:** borrador para revisión
> **Contenido:** contrato de las 6 herramientas (parámetros, devoluciones, errores) · comportamiento ante entradas válidas/inválidas/vacías/límite · matriz de trazabilidad.
> **Nota:** los tipos son conceptuales (no esquemas JSON ni firmas de código).

---

## PARTE A — Catálogo general

| ID | Nombre | Propósito | Requisitos que cumple | Caso de uso |
|----|--------|-----------|----------------------|-------------|
| H-01 | `cargar_tareas` | Leer y validar un CSV de tareas desde una ruta local | RF-02, RF-08, RF-09 | CU-03, CU-09, CU-10 |
| H-02 | `informe_completo` | Generar el informe con las 4 métricas | RF-03, RF-10, RF-11, RF-12, RF-16 | CU-04 |
| H-03 | `informe_por_responsable` | Generar el informe filtrado por responsable | RF-04, RF-15, RF-16 | CU-05 |
| H-04 | `detectar_vencidas` | Listar tareas vencidas | RF-05, RF-12, RF-13, RF-14, RF-16 | CU-06 |
| H-05 | `proximas_entregas` | Listar entregas dentro de un horizonte de días | RF-06, RF-16 | CU-07 |
| H-06 | `informe_rango_fechas` | Generar el informe acotado a un rango de fechas | RF-07, RF-16 | CU-08 |

> **Decisión de diseño transversal:** solo H-01 toca el disco. H-02 a H-06 operan sobre la colección ya cargada en la sesión. Si no hay nada cargado, devuelven el código `sin_datos`. Esto sostiene **RNF-02** (el servidor no actúa fuera del archivo indicado).

---

## PARTE B — Comportamiento resumen

| Herramienta | Entrada válida | Entrada inválida | Colección vacía | Caso límite |
|-------------|----------------|------------------|-----------------|-------------|
| H-01 `cargar_tareas` | Carga y devuelve totales | Error identificando el problema | `exitosa` con 0 tareas y advertencia | Fecha = hoy, filas duplicadas, columnas extra |
| H-02 `informe_completo` | Calcula las 4 secciones | (sin parámetros) | `sin_datos` | Fecha = hoy no cuenta como vencida |
| H-03 `informe_por_responsable` | Filtra y calcula | `responsable_vacio` si vacío | `sin_datos` | Responsable sin tareas → informe en 0 |
| H-04 `detectar_vencidas` | Lista vencidas | (sin parámetros) | `sin_datos` | Completada no cuenta; fecha = hoy no cuenta |
| H-05 `proximas_entregas` | Lista por horizonte | `parametro_invalido` | `sin_datos` | Fecha = hoy inclusive |
| H-06 `informe_rango_fechas` | Filtra por rango | `fecha_invalida` / `rango_invalido` | `sin_datos` | Extremos del rango inclusive |

---

## PARTE C — Contrato y comportamiento por herramienta

### H-01 `cargar_tareas`

**Propósito:** leer un CSV en la ruta indicada, validarlo y construir la colección de tareas en memoria.

#### Parámetros

| Parámetro | Tipo conceptual | Obligatorio | Valores permitidos |
|-----------|-----------------|-------------|--------------------|
| `ruta_archivo` | texto (ruta) | **Sí** | Ruta local a un archivo legible. No se aceptan directorios ni URLs. |
| `politica_error` | enumerado | No (por defecto: `tolerante`) | `estricto` (rechaza todo el archivo ante una fila inválida) o `tolerante` (descarta filas inválidas y advierte). Por defecto `tolerante` (DEC-09). |

#### Datos devueltos

| Campo | Tipo conceptual | Descripción |
|-------|-----------------|-------------|
| `estado_carga` | enumerado | `exitosa`, `exitosa_con_advertencias` o `fallida`. |
| `total_leidas` | número | Filas de datos leídas (sin encabezado). |
| `total_cargadas` | número | Filas válidas incorporadas. |
| `total_descartadas` | número | Filas descartadas por inválidas (0 en modo estricto si la carga es exitosa). |
| `advertencias` | lista de texto | Avisos (duplicados, filas descartadas, archivo vacío). Vacía si no hay. |

#### Errores posibles

| Código | Condición | Caso de uso |
|--------|-----------|-------------|
| `archivo_no_encontrado` | La ruta no corresponde a un archivo existente | CU-10-E1 |
| `no_es_archivo` | La ruta es un directorio | CU-10-E2 |
| `acceso_denegado` | Sin permiso de lectura | CU-10-E3 |
| `columnas_faltantes` | Faltan columnas requeridas del encabezado | CU-09-E1 |
| `codificacion_invalida` | El archivo no es UTF-8 legible | CU-09-E5 |
| `filas_invalidas` | Filas con estado/prioridad/fecha inválidos, en modo estricto | CU-09-E2/E3/E4 |

#### Comportamiento

- **Válida:** carga la colección completa; `exitosa` con `total_descartadas = 0`.
- **Inválida:** en modo estricto, `filas_invalidas` y no carga nada; en tolerante, descarta la fila y advierte.
- **Vacía (0 filas):** `exitosa` con 0 tareas y advertencia "El archivo no contiene tareas". No es error (CU-03-E1).
- **Límite:** fecha = hoy se carga normalmente; filas duplicadas se informan y se conserva la primera (DEC-10); columnas extra se ignoran con advertencia (DEC-02); responsable vacío se agrupa bajo `(sin responsable)` (DEC-11).

---

### H-02 `informe_completo`

**Propósito:** generar el informe con las 4 métricas sobre toda la colección cargada.

#### Parámetros

| Parámetro | Tipo conceptual | Obligatorio | Valores permitidos |
|-----------|-----------------|-------------|--------------------|
| — | — | — | No acepta parámetros de filtro. |

#### Datos devueltos

| Campo | Tipo conceptual | Descripción |
|-------|-----------------|-------------|
| `seccion_por_estado` | conteo | Tareas agrupadas por `estado`. |
| `seccion_vencidas` | lista + total | Vencidas (no completadas, `fecha_limite` < hoy) y su cantidad. |
| `seccion_carga_por_responsable` | conteo | Tareas agrupadas por `responsable`. |
| `seccion_proximas_entregas` | lista + total | Tareas con `fecha_limite` en el horizonte por defecto. |
| `total_tareas` | número | Total de la colección. |
| `fecha_referencia` | fecha | La fecha usada como "hoy". |

#### Errores posibles

| Código | Condición | Caso de uso |
|--------|-----------|-------------|
| `sin_datos` | No hay tareas cargadas | CU-04-E1 |

#### Comportamiento

- **Válida:** calcula las 4 secciones.
- **Vacía (sin datos cargados):** `sin_datos`.
- **Límite:** todas completadas → vencidas en 0 (CU-04-E2); fecha = hoy no cuenta como vencida; responsables repetidos se agrupan.

---

### H-03 `informe_por_responsable`

**Propósito:** generar el informe acotado a las tareas de un responsable.

#### Parámetros

| Parámetro | Tipo conceptual | Obligatorio | Valores permitidos |
|-----------|-----------------|-------------|--------------------|
| `responsable` | texto | **Sí** | Nombre tal como aparece en el CSV. La coincidencia es **normalizada** (sin mayúsculas ni acentos, con trim) (DEC-13). |

#### Datos devueltos

| Campo | Tipo conceptual | Descripción |
|-------|-----------------|-------------|
| `responsable` | texto | El responsable consultado (eco). |
| `total_responsable` | número | Tareas de ese responsable. |
| `seccion_por_estado` | conteo | Estados del subconjunto. |
| `seccion_vencidas` | lista + total | Vencidas del subconjunto. |
| `seccion_proximas_entregas` | lista + total | Próximas entregas del subconjunto. |

#### Errores posibles

| Código | Condición | Caso de uso |
|--------|-----------|-------------|
| `sin_datos` | No hay tareas cargadas | (transversal) |
| `responsable_vacio` | El parámetro `responsable` viene vacío | (validación de entrada) |

#### Comportamiento

- **Válida:** filtra y calcula.
- **Inválida:** `responsable_vacio` si viene vacío.
- **Vacía (sin datos cargados):** `sin_datos`.
- **Límite:** responsable sin tareas → informe en 0, no error (CU-05-E1); coincidencia normalizada, "Maria"=="MARÍA" (DEC-13).

---

### H-04 `detectar_vencidas`

**Propósito:** listar las tareas vencidas al momento de la consulta.

#### Parámetros

| Parámetro | Tipo conceptual | Obligatorio | Valores permitidos |
|-----------|-----------------|-------------|--------------------|
| — | — | — | No acepta parámetros. |

#### Datos devueltos

| Campo | Tipo conceptual | Descripción |
|-------|-----------------|-------------|
| `total_vencidas` | número | Cantidad de tareas vencidas. |
| `tareas` | Lista | Cada vencida con `titulo`, `responsable`, `estado`, `fecha_limite`, `prioridad`. |
| `fecha_referencia` | fecha | La fecha usada como "hoy". |

#### Errores posibles

| Código | Condición | Caso de uso |
|--------|-----------|-------------|
| `sin_datos` | No hay tareas cargadas | (transversal) |

#### Comportamiento

- **Válida:** lista las no completadas con `fecha_limite` < hoy.
- **Vacía (sin datos cargados):** `sin_datos`.
- **Límite:** sin vencidas → total 0, no error (CU-06-E1); completada no cuenta (CU-06-E2); fecha = hoy no cuenta (CU-06-E3); orden por `fecha_limite` ascendente (DEC-16).

---

### H-05 `proximas_entregas`

**Propósito:** listar las tareas con fecha límite dentro de un horizonte de días.

#### Parámetros

| Parámetro | Tipo conceptual | Obligatorio | Valores permitidos |
|-----------|-----------------|-------------|--------------------|
| `horizonte_dias` | número entero | No (por defecto: 7) | Entero positivo. Por defecto 7 días (DEC-15). Se rechazan valores no positivos. |

#### Datos devueltos

| Campo | Tipo conceptual | Descripción |
|-------|-----------------|-------------|
| `horizonte_dias` | número | El horizonte usado (eco). |
| `total_entregas` | número | Cantidad de tareas en el horizonte. |
| `tareas` | lista | Las tareas, ordenadas por `fecha_limite` ascendente. |
| `fecha_referencia` | fecha | La fecha base ("hoy"). |

#### Errores posibles

| Código | Condición | Caso de uso |
|--------|-----------|-------------|
| `sin_datos` | No hay tareas cargadas | (transversal) |
| `parametro_invalido` | `horizonte_dias` no es un número positivo | CU-07-E2 |

#### Comportamiento

- **Válida:** lista por horizonte, extremos inclusive.
- **Inválida:** `parametro_invalido` si no es positivo.
- **Vacía (sin datos cargados):** `sin_datos`.
- **Límite:** sin entregas en horizonte → total 0 (CU-07-E1); fecha = hoy sí se lista; completada dentro del horizonte se excluye (DEC-14).

---

### H-06 `informe_rango_fechas`

**Propósito:** generar el informe acotado a las tareas cuya fecha límite cae en un rango.

#### Parámetros

| Parámetro | Tipo conceptual | Obligatorio | Valores permitidos |
|-----------|-----------------|-------------|--------------------|
| `fecha_inicio` | fecha (`AAAA-MM-DD`) | **Sí** | Fecha parseable. |
| `fecha_fin` | fecha (`AAAA-MM-DD`) | **Sí** | Fecha parseable, igual o posterior a `fecha_inicio`. |

#### Datos devueltos

| Campo | Tipo conceptual | Descripción |
|-------|-----------------|-------------|
| `rango` | par de fechas | El rango consultado (eco). |
| `total_en_rango` | número | Cantidad de tareas en el rango. |
| `seccion_por_estado` | conteo | Estados del subconjunto. |
| `seccion_vencidas` | lista + total | Vencidas del subconjunto. |
| `seccion_carga_por_responsable` | conteo | Carga por responsable del subconjunto. |

#### Errores posibles

| Código | Condición | Caso de uso |
|--------|-----------|-------------|
| `sin_datos` | No hay tareas cargadas | (transversal) |
| `fecha_invalida` | Una fecha no es parseable | CU-08-E3 |
| `rango_invalido` | `fecha_inicio` > `fecha_fin` | CU-08-E1 |

#### Comportamiento

- **Válida:** filtra por rango, extremos inclusive.
- **Inválida:** `fecha_invalida` o `rango_invalido`.
- **Vacía (sin datos cargados):** `sin_datos`.
- **Límite:** rango vacío → total 0 (CU-08-E2); tarea justo en inicio o fin sí se incluye.

---
---

## PARTE D — Matriz de trazabilidad

### D.1 Caso de uso → Requisito → Herramienta → Prueba

| Caso de uso | Requisito(s) | Herramienta | Prueba(s) |
|-------------|--------------|-------------|-----------|
| CU-01 Conectar servidor | RF-01 | (protocolo MCP) | CP-37, CP-40 |
| CU-02 Listar herramientas | RF-01 | (protocolo MCP) | CP-37 |
| CU-03 Cargar CSV | RF-02, RF-08, RF-09 | H-01 | CP-01, CP-02, CP-16 |
| CU-04 Informe completo | RF-03, RF-10, RF-11, RF-12, RF-16 | H-02 | CP-18, CP-19, CP-20, CP-21, CP-38 |
| CU-05 Informe por responsable | RF-04, RF-15, RF-16 | H-03 | CP-26, CP-27, CP-28 |
| CU-06 Detectar vencidas | RF-05, RF-12, RF-13, RF-14, RF-16 | H-04 | CP-22, CP-23, CP-24, CP-25, CP-38 |
| CU-07 Próximas entregas | RF-06, RF-16 | H-05 | CP-29, CP-30, CP-31 |
| CU-08 Informe por rango | RF-07, RF-16 | H-06 | CP-32, CP-33, CP-34, CP-35, CP-36 |
| CU-09 CSV inválido | RF-08 | H-01 | CP-03 a CP-09, CP-11 |
| CU-10 Archivo inexistente | RF-09 | H-01 | CP-12, CP-13, CP-14, CP-17 |

### D.2 Requisito no funcional → componente afectado → verificación

| RNF | Componente afectado | Verificación |
|-----|---------------------|--------------|
| RNF-02 | H-01 / acceso a disco | CP-15, CP-16; revisión de código |
| RNF-03 | Todas las herramientas | CP-17; revisión de respuestas |
| RNF-04 | H-02 | Prueba de rendimiento (pendiente) |
| RNF-05 | Servidor completo | CP-40 |
| RNF-06 | Todos los mensajes | Revisión manual |
| RNF-07 | Servidor completo | CP de memoria (pendiente) |
| RNF-08 | Servidor completo | Revisión de código |
| RNF-09 | H-01 / manejo de errores | CP-17 |
| RNF-10 | H-01 | CP-16 |
| RNF-11 | Servidor / sesión | CP-39 |
| RNF-12 | H-02 a H-06 | CP-38 |

### D.3 Cobertura y huecos

- **Todos** los RF (RF-01 a RF-16) tienen caso de uso y al menos una prueba. Sin huérfanos.
- **Todos** los CU (CU-01 a CU-10) están ligados a un requisito.
- **Huecos abiertos:** ninguno. Todas las políticas están resueltas en `decisiones.md` (DEC-01 a DEC-26).

---

## Pendientes del documento

Los puntos que antes figuraban como `[DEFINIR]` están **resueltos** en `decisiones.md` (DEC-01 a DEC-26):

- Valor por defecto de `politica_error` en H-01 → `tolerante` (DEC-09).
- Horizonte por defecto de `horizonte_dias` en H-05 → 7 días (DEC-15).
- Política de coincidencia de `responsable` en H-03 → normalizada (DEC-13).
- `informe_por_responsable` **no** incluye carga por responsable (DEC-17).
- Tarea completada en "próximas entregas" → se excluye (DEC-14).
- Orden de la lista de vencidas → por `fecha_limite` ascendente (DEC-16).

Quedan abiertos solo los siguientes:

- ~~Asignar prueba formal de rendimiento (RNF-04, umbral DEC-25) y de memoria (RNF-07).~~ **Resuelto (2026-10-17):** rendimiento → `tests/test_rendimiento.py` (10.000 filas en menos de 2 s; medido: 0,30 s); memoria → `tests/test_memoria.py` (llamadas consecutivas y recargas sin crecimiento sostenido).
- Revisar la matriz de trazabilidad (Parte D) cada vez que se agregue una herramienta o requisito.
