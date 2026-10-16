# 0. Decisiones resueltas — TaskReporter MCP

> **Versión del documento:** 1.0
> **Fecha:** 2026-10-11
> **Objetivo:** registrar en un solo lugar las decisiones que cierran los puntos `[DEFINIR]` de la documentación. Cada decisión tiene un ID (`DEC-xx`) y se referencia desde los demás documentos.

---

## 0.1 Decisiones sobre el formato del CSV

| ID | Tema | Decisión | Efecto |
|----|------|----------|--------|
| DEC-01 | Columnas requeridas | Se exigen las 5 columnas por **nombre**: `titulo`, `responsable`, `estado`, `fecha_limite`, `prioridad`. El **orden no importa** (se mapean por nombre de encabezado). | S-01 |
| DEC-02 | Columnas extra | Se **ignoran con advertencia**. No son error. | S-01, D-03 |
| DEC-03 | Separador | Solo **coma** `,`. No se admite `;` en la V1. | S-02 |
| DEC-04 | Codificación | **UTF-8**, con o sin BOM. Cualquier otra → `codificacion_invalida`. | S-03 |
| DEC-05 | Formato de fecha | Solo **`AAAA-MM-DD`** (ISO 8601). No se acepta con hora. | S-04 |
| DEC-06 | Estados válidos | Lista cerrada: `pendiente`, `en_curso`, `completada`. Comparación **sin distinguir mayúsculas**. | S-06 |
| DEC-07 | Prioridades válidas | Lista cerrada: `alta`, `media`, `baja`. Comparación **sin distinguir mayúsculas**. | S-07 |
| DEC-08 | Tamaño máximo | **5 MB** y **10.000 filas**. Por encima → error `archivo_demasiado_grande`. | S-10 |

---

## 0.2 Decisiones sobre validación y carga (H-01)

| ID | Tema | Decisión | Efecto |
|----|------|----------|--------|
| DEC-09 | Política de error por defecto | **`tolerante`**: se descartan las filas inválidas y se advierte. El parámetro `politica_error` permite pedir `estricto` (rechaza todo el archivo). | D-01, B-05 |
| DEC-10 | Filas duplicadas (mismo título + responsable) | Se conserva **la primera** aparición; se advierte con el conteo de duplicadas descartadas. | D-02, CU-03-E3 |
| DEC-11 | Responsable vacío en una fila | Se **acepta**: la tarea queda "sin responsable" y se agrupa bajo la etiqueta `(sin responsable)`. | comportamiento H-01 |

---

## 0.3 Decisiones sobre cálculo y presentación

| ID | Tema | Decisión | Efecto |
|----|------|----------|--------|
| DEC-12 | Fecha "hoy" | Se usa la **fecha real del sistema**. Internamente el cálculo recibe la fecha como parámetro para permitir pruebas determinísticas, pero **no** es un parámetro público de herramienta. | B-04, CP-25 |
| DEC-13 | Coincidencia de responsable | **Normalizada**: sin distinguir mayúsculas, sin acentos, con `trim` de espacios. "Maria" == "MARÍA" == " maria ". | D-04, CU-05-E2 |
| DEC-14 | "Próximas entregas" y tareas completadas | Se **excluyen** las completadas (una tarea entregada ya no es "próxima entrega"). | D-05, CU-07-E3 |
| DEC-15 | Horizonte por defecto de `proximas_entregas` | **7 días**. | D-06, CU-07 |
| DEC-16 | Orden de la lista de vencidas | Por **`fecha_limite` ascendente** (la más vencida primero). | D-07 |
| DEC-17 | `informe_por_responsable` y carga por responsable | **No** incluye esa sección (no tiene sentido para un solo responsable). Solo H-02 y H-06 la incluyen. | contrato H-03 |
| DEC-18 | `fecha_referencia` en todas las herramientas | **Sí**: H-02 a H-06 devuelven siempre `fecha_referencia`. H-01 no (no calcula fechas). | RF-12 |

---

## 0.4 Decisiones de modelo y sesión

| ID | Tema | Decisión | Efecto |
|----|------|----------|--------|
| DEC-19 | `Responsable` como entidad | **No** es entidad propia: es un campo `texto` de `Tarea`. La agrupación se hace sobre el valor normalizado (DEC-13). | modelo de entidades |
| DEC-20 | Dónde vive la lógica de "vencida" | Es una **función de cálculo**, no un atributo de `Tarea`. Se evalúa en cada consulta. | B-03, RF-13 |
| DEC-21 | Identidad del `Informe` | Es un **contenedor descartable** (valor), sin identidad persistente. Se descarta tras la respuesta. | modelo de entidades |
| DEC-22 | Modelo de sesión | **Colección única**: cada `cargar_tareas` **reemplaza** la anterior. No hay colecciones históricas ni múltiples CSV a la vez. | D-08, RIES-07 |
| DEC-23 | Rutas con `..` | El servidor usa la **ruta literal** que indica el usuario (resolviendo `..`). No construye rutas propias ni accede a archivos no indicados. | CP-15, RNF-02 |

---

## 0.5 Decisiones técnicas (V1)

| ID | Tema | Decisión | Efecto |
|----|------|----------|--------|
| DEC-24 | Dependencias | Lista cerrada: **`mcp`** (SDK oficial de Python) + **biblioteca estándar**. Ninguna otra dependencia en la V1. | R-03 |
| DEC-25 | Umbral de rendimiento | **10.000 filas** en menos de **2 segundos**. | RNF-04 |
| DEC-26 | Caso de error en la demo | **No** se muestra en la demo de 3 min; se reserva para preguntas. | demo |

---

## 0.6 Pendientes de este documento

- Ninguno. Todas las decisiones abiertas de la V1 están resueltas arriba.
- Si un supuesto resultara incorrecto en la implementación, se debe actualizar la decisión correspondiente **y** su referencia en el documento afectado.
