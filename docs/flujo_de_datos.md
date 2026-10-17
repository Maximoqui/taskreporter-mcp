# 3. Flujo de datos y modelo de entidades — TaskReporter MCP

> **Versión del documento:** 1.1
> **Estado:** borrador para revisión
> **Contenido:** flujo de datos (DFD) · modelo de entidades (equivalente a diagrama de clases).
> **Nota:** se usa "entidades" en lugar de "clases" porque el modelo es conceptual, no un esquema de código.

---

## PARTE A — Flujo de datos (DFD)

### A.1 Visión general del recorrido

La información recorre siete etapas. En cada una, los datos cambian de forma:

1. **Pregunta del usuario** — texto en lenguaje natural ("¿cuántas vencidas tenemos?").
2. **Interpretación del agente** — el agente identifica la intención y la mapea a una herramienta MCP con sus parámetros.
3. **Llamada a la herramienta** — el agente invoca H-01 a H-06 con los parámetros resueltos.
4. **Lectura del CSV** (solo si es H-01) — el servidor abre el archivo en la ruta indicada.
5. **Validación** (solo si es H-01) — se verifican formato y filas; se separan válidas de inválidas.
6. **Cálculo del informe** — sobre la colección (o subconjunto) se computan conteos, vencidas, carga y entregas.
7. **Respuesta al agente** — el servidor devuelve un resultado estructurado; el agente lo traduce a lenguaje natural.

### A.2 Procesos, almacenes y flujos

#### Entidades (nodos)

| ID | Entidad | Tipo | Descripción |
|----|---------|------|-------------|
| E-1 | Usuario humano | Actor | Formula la pregunta y provee la ruta del CSV. |
| E-2 | Agente de IA | Proceso externo | Interpreta, invoca herramientas y presenta resultados. |
| P-1 | Interpretación de intención | Proceso | Mapea lenguaje natural → herramienta + parámetros. |
| P-2 | Enrutamiento a herramienta | Proceso | Selecciona H-01 a H-06 según la intención. |
| P-3 | Lectura de archivo | Proceso | Abre y lee el CSV en la ruta indicada. |
| P-4 | Validación | Proceso | Verifica formato, columnas y valores; clasifica filas. |
| P-5 | Cálculo de métricas | Proceso | Computa conteos, vencidas, carga y entregas. |
| P-6 | Construcción de respuesta | Proceso | Arma el resultado estructurado a devolver. |
| A-1 | Archivo CSV en disco | Almacén externo | Fuente de verdad de las tareas. Solo lectura. |
| A-2 | Colección de tareas en memoria | Almacén temporal | Estado de la sesión; se descarta al cerrar. |
| A-3 | Catálogo de herramientas | Almacén estático | Definición de H-01 a H-06. |

#### Flujos entre entidades

| ID | Flujo | De → A | Contenido |
|----|-------|--------|-----------|
| D-1 | Pregunta en lenguaje natural | E-1 → E-2 | Texto libre. |
| D-2 | Intención resuelta | E-2 → P-1 | Texto + contexto. |
| D-3 | Herramienta + parámetros | P-1 → P-2 | Elección de herramienta y argumentos. |
| D-4 | Solicitud de catálogo | E-2 → A-3 | (solo CU-02) petición de herramientas. |
| D-5 | Catálogo de herramientas | A-3 → E-2 | Lista de H-01 a H-06. |
| D-6 | Ruta del archivo | P-2 → P-3 | Ruta local (solo H-01). |
| D-7 | Contenido crudo del CSV | A-1 → P-3 | Bytes del archivo. |
| D-8 | Filas parseadas | P-3 → P-4 | Filas sin validar. |
| D-9 | Filas válidas | P-4 → A-2 | Filas incorporadas. |
| D-10 | Filas inválidas / advertencias | P-4 → P-6 | Filas descartadas y avisos. |
| D-11 | Colección (o subconjunto) | A-2 → P-5 | Datos a calcular. |
| D-12 | Métricas calculadas | P-5 → P-6 | Conteos, vencidas, carga, entregas. |
| D-13 | Resultado estructurado | P-6 → E-2 | Objeto de resultado de la herramienta. |
| D-14 | Respuesta en lenguaje natural | E-2 → E-1 | Texto presentado al usuario. |
| D-15 | Error estructurado | P-2/P-3/P-4 → E-2 | Código + mensaje (cuando falla). |

### A.3 Recorrido por escenario

#### Escenario A — Generar informe completo (CU-04)
```
E-1 →(D-1)→ E-2 →(D-2)→ P-1 →(D-3)→ P-2 →(D-11)→ A-2 →(D-11)→ P-5 →(D-12)→ P-6 →(D-13)→ E-2 →(D-14)→ E-1
```
- No participan A-1, P-3 ni P-4 (el CSV ya está en A-2).

#### Escenario B — Cargar un CSV (CU-03)
```
E-1 →(D-1)→ E-2 →(D-2)→ P-1 →(D-3)→ P-2 →(D-6)→ P-3 →(D-7)← A-1
P-3 →(D-8)→ P-4 →(D-9)→ A-2
P-4 →(D-10)→ P-6 →(D-13)→ E-2 →(D-14)→ E-1
```
- Es el único escenario que toca A-1 (el disco). P-4 separa válidas (→ A-2) de inválidas (→ P-6).

#### Escenario C — Archivo inexistente (CU-10)
```
E-1 →(D-1)→ E-2 →(D-2)→ P-1 →(D-3)→ P-2 →(D-6)→ P-3
P-3 ─(no puede leer A-1)→(D-15)→ E-2 →(D-14)→ E-1
```
- P-3 no accede a A-1 y emite un error estructurado. A-2 no se modifica.

### A.4 Observaciones de diseño del flujo

- **Un solo punto de acceso al disco:** solo P-3 (invocado por H-01) lee A-1. Sostiene **RNF-02**.
- **A-2 es efímero:** la colección vive solo en la sesión. Sostiene **R-05** y **RNF-11**.
- **El agente no ve el CSV:** E-2 recibe resultados ya calculados (D-13), nunca el archivo crudo. Refuerza **RNF-03**.
- **Los errores son estructurados:** D-15 lleva código + mensaje, no trazas técnicas crudas (**RNF-09**).

---
---

## PARTE B — Modelo de entidades

### B.1 Entidades

#### Tarea

| Atributo | Tipo conceptual | Descripción |
|----------|-----------------|-------------|
| `titulo` | texto | Nombre de la tarea. |
| `responsable` | texto | Quién la tiene asignada. Referencia a `Responsable`. |
| `estado` | enumerado | `pendiente`, `en_curso`, `completada` (DEC-06). No incluye "vencida". |
| `fecha_limite` | fecha | Fecha de entrega en `AAAA-MM-DD`. |
| `prioridad` | enumerado | `alta`, `media`, `baja` (DEC-07). |

**Responsabilidades:** conservar sus datos sin modificar; exponer si está vencida (derivado, no almacenado).

**Nota de diseño:** `vencida` **no** es un atributo. Se calcula en cada consulta: `estado != completada` **y** `fecha_limite < hoy`.

#### Responsable

| Atributo | Tipo conceptual | Descripción |
|----------|-----------------|-------------|
| `nombre` | texto | Identificador del responsable. |

**Responsabilidades:** agrupar las tareas a su cargo; servir de clave para la sección de carga.

> **Decidido (DEC-19):** `Responsable` **no** es una entidad propia: es un campo `texto` de `Tarea`. La sección de carga agrupa sobre el valor **normalizado** (sin mayúsculas ni acentos, DEC-13). Se describe aquí para dejar constancia de la decisión.

#### Archivo de tareas

| Atributo | Tipo conceptual | Descripción |
|----------|-----------------|-------------|
| `ruta` | texto (ruta) | Ruta local al CSV. Único archivo que el sistema puede leer. |
| `codificacion` | texto | UTF-8 (asumido). |
| `separador` | texto | Coma `,` (DEC-03). |

**Responsabilidades:** ser el **único** punto de acceso al disco; leer el contenido crudo y entregarlo al `Validador`. **Nunca** escribir ni modificar.

#### Validador

| Atributo | Tipo conceptual | Descripción |
|----------|-----------------|-------------|
| `columnas_requeridas` | lista | Las 5 columnas del CSV. |
| `estados_validos` | conjunto | `pendiente`, `en_curso`, `completada` (DEC-06). |
| `prioridades_validas` | conjunto | `alta`, `media`, `baja` (DEC-07). |
| `politica_error` | enumerado | `tolerante` por defecto (DEC-09); `estricto` opcional. |

**Responsabilidades:** verificar formato (encabezado, codificación, fecha) y validez fila por fila; separar filas válidas de inválidas; producir advertencias. **No** calcula métricas.

#### Informe

| Atributo | Tipo conceptual | Descripción |
|----------|-----------------|-------------|
| `fecha_referencia` | fecha | La fecha usada como "hoy". |
| `seccion_por_estado` | conteo | Tareas agrupadas por estado. |
| `seccion_vencidas` | lista + total | Vencidas y su cantidad. |
| `seccion_carga_por_responsable` | conteo | Tareas agrupadas por responsable. |
| `seccion_proximas_entregas` | lista + total | Entregas en el horizonte. |
| `total_tareas` | número | Total del conjunto evaluado. |

**Responsabilidades:** encapsular el resultado de un cálculo; ser el objeto devuelto al agente. **No** accede al disco ni valida filas.

#### Herramienta expuesta

| Atributo | Tipo conceptual | Descripción |
|----------|-----------------|-------------|
| `nombre` | texto | Identificador MCP (p. ej. `cargar_tareas`). |
| `proposito` | texto | Descripción para el catálogo. |
| `parametros` | lista | Parámetros con su tipo y obligatoriedad. |
| `requisitos` | lista | RF que cumple (trazabilidad). |

**Responsabilidades:** definir un punto de entrada del protocolo; orquestar Validador / cálculo / `Informe`. **No** contiene la lógica de cálculo.

#### Servidor (orquestador)

| Atributo | Tipo conceptual | Descripción |
|----------|-----------------|-------------|
| `coleccion_cargada` | colección de Tarea | Estado de la sesión (A-2). Vacío si nada se cargó. |

**Responsabilidades:** mantener la colección en memoria; enrutar cada herramienta; garantizar que solo H-01 toque el disco; descartar la colección al cerrar.

### B.2 Relaciones y cardinalidad

| Relación | Cardinalidad | Descripción |
|----------|--------------|-------------|
| `Responsable` ↔ `Tarea` | 1 a N | Un responsable tiene muchas tareas; una tarea tiene un responsable. |
| `Archivo de tareas` → `Tarea` | 1 a N | Un archivo produce muchas tareas al cargarse. |
| `Validador` → `Tarea` | 1 a N | El validador clasifica cada fila en una tarea (válida) o la descarta. |
| `Servidor` → `Archivo de tareas` | 1 a 1 (por sesión) | La sesión referencia un único archivo en A-2. |
| `Servidor` → `Tarea` | 1 a N | El servidor mantiene la colección de tareas. |
| `Informe` ← `Tarea` | N a 1 | Un informe se construye sobre muchas tareas (o subconjunto). |
| `Herramienta` → `Informe` | 1 a 0..1 | Cada herramienta de informe produce a lo sumo un `Informe`. |
| `Herramienta expuesta` → `Servidor` | N a 1 | Muchas herramientas operan sobre un servidor. |

### B.3 Decisión de diseño: separar validación, cálculo y presentación

| Capa | Entidad | Hace | No hace |
|------|---------|------|---------|
| **Validación** | `Validador` | Verificar formato y valores; clasificar filas | Calcular métricas ni armar respuestas |
| **Cálculo** | `Servidor` (métricas) | Computar conteos, vencidas, carga, entregas | Leer el disco ni validar filas |
| **Presentación** | `Informe` | Encapsular el resultado estructurado | Acceder a datos ni calcular |

**Por qué se separa:**

1. **Cambio independiente.** Cambiar la regla de "vencida" toca solo el cálculo; cambiar el formato del CSV toca solo el validador; cambiar la forma del resultado toca solo `Informe`.
2. **Prueba aislada.** Se puede probar el `Validador` sin calcular nada, y el cálculo con colecciones armadas a mano, sin un CSV real.
3. **Seguridad.** Al confinar el acceso al disco en `Archivo de tareas` / `Validador`, el cálculo nunca ve rutas ni archivos. Refuerza **RNF-02** y **RNF-03**.
4. **Reutilización.** La misma capa de cálculo alimenta H-02 a H-06; solo cambia el subconjunto de entrada.

---

## Pendientes del documento

Los puntos que antes figuraban como `[DEFINIR]` están **resueltos** en `decisiones.md` (DEC-01 a DEC-26):

- "Hoy" se resuelve con la **fecha real del sistema** dentro de P-5; se inyecta internamente para pruebas, pero no es parámetro público (DEC-12).
- `Responsable` **no** es entidad propia: es un campo `texto` de `Tarea` con agrupación normalizada (DEC-19).
- La lógica de "vencida" vive como **función de cálculo**, no como atributo de `Tarea` (DEC-20).
- El `Informe` es un **contenedor descartable** (valor) sin identidad persistente (DEC-21).
- El `Servidor` mantiene una **colección única**, reemplazada en cada `cargar_tareas` (DEC-22).

Quedan abiertos solo los siguientes:

- ~~Confirmar si debe existir un flujo para cerrar la sesión y limpiar A-2 explícitamente.~~ **Resuelto (2026-10-17):** la limpieza permanece **implícita al cerrar el proceso**; no se agrega una herramienta de cierre. Cada proceso nuevo arranca sin colección (RNF-11), comportamiento verificado por la prueba CP-39 (`tests/test_sesiones.py`).
