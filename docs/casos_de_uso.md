# 2. Casos de uso, pruebas y demo — TaskReporter MCP

> **Versión del documento:** 1.1
> **Estado:** borrador para revisión
> **Contenido:** casos de uso (CU-01 a CU-10) · plan de pruebas (CP-01 a CP-40) · guion de demo.
> **Convención de excepciones:** cada caso de uso numera sus excepciones de forma única (`CU-XX-E1`, `CU-XX-E2`, …).

---

## Índice de casos de uso

| ID | Nombre | Actor principal | Herramienta |
|----|--------|-----------------|-------------|
| CU-01 | Conectar el servidor al agente | U-02 Agente | (protocolo MCP) |
| CU-02 | Listar herramientas disponibles | U-02 Agente | (protocolo MCP) |
| CU-03 | Cargar un CSV de tareas | U-02 Agente / U-01 Humano | H-01 `cargar_tareas` |
| CU-04 | Generar informe completo | U-02 Agente / U-01 Humano | H-02 `informe_completo` |
| CU-05 | Generar informe filtrado por responsable | U-02 Agente / U-01 Humano | H-03 `informe_por_responsable` |
| CU-06 | Detectar tareas vencidas | U-02 Agente / U-01 Humano | H-04 `detectar_vencidas` |
| CU-07 | Consultar próximas entregas | U-02 Agente / U-01 Humano | H-05 `proximas_entregas` |
| CU-08 | Solicitar informe por rango de fechas | U-02 Agente / U-01 Humano | H-06 `informe_rango_fechas` |
| CU-09 | Manejar un CSV con formato inválido | U-02 Agente | H-01 `cargar_tareas` |
| CU-10 | Manejar un archivo inexistente o ilegible | U-02 Agente | H-01 `cargar_tareas` |

---

## CU-01 — Conectar el servidor al agente

**Actor principal:** U-02 Agente de IA
**Participantes:** U-01 Humano (inicia la sesión), el servidor TaskReporter.

### Precondiciones
- El servidor TaskReporter está instalado y es ejecutable en la máquina local.
- U-01 conoce la ruta de invocación del servidor (definida por U-03).

### Flujo principal
1. U-01 configura el agente para que use TaskReporter como servidor MCP.
2. U-01 inicia una conversación con el agente.
3. El agente invoca la negociación MCP con el servidor.
4. El servidor responde con su identidad y versión.
5. La sesión queda establecida; el agente queda listo para listar herramientas (CU-02).

### Excepciones

| ID | Condición | Respuesta del sistema |
|----|-----------|-----------------------|
| CU-01-E1 | El servidor no puede iniciar (binario/ruta incorrecta) | El agente informa a U-01 que el servidor no está disponible y sugiere revisar la configuración. No se continúa. |
| CU-01-E2 | El servidor inicia pero la versión del protocolo MCP no es compatible | El agente informa la incompatibilidad de versión y no expone herramientas. |

### Postcondiciones
- **Exitosa:** existe una sesión MCP activa entre el agente y el servidor.
- **Fallida:** no hay sesión; el agente informa a U-01.

---

## CU-02 — Listar herramientas disponibles

**Actor principal:** U-02 Agente de IA
**Participantes:** el servidor TaskReporter.

### Precondiciones
- CU-01 se completó exitosamente (hay sesión activa).

### Flujo principal
1. El agente solicita al servidor el catálogo de herramientas.
2. El servidor devuelve la lista de herramientas expuestas (H-01 a H-06), cada una con su nombre, propósito y parámetros.
3. El agente dispone del catálogo para futuras llamadas.

### Excepciones

| ID | Condición | Respuesta del sistema |
|----|-----------|-----------------------|
| CU-02-E1 | No hay sesión activa (CU-01 falló o fue cerrada) | El servidor rechaza la solicitud indicando que primero debe establecerse la sesión. |

### Postcondiciones
- **Exitosa:** el agente conoce las herramientas disponibles y sus parámetros.
- **Fallida:** no hay catálogo; el agente no puede invocar herramientas.

---

## CU-03 — Cargar un CSV de tareas

**Actor principal:** U-02 Agente (a petición de U-01)
**Participantes:** U-01 Humano (proporciona la ruta), el servidor TaskReporter.
**Herramienta:** H-01 `cargar_tareas`.

### Precondiciones
- Hay sesión activa (CU-01).
- U-01 conoce la ruta absoluta o relativa del CSV.
- El archivo existe y es legible por el proceso (ver CU-10 para el caso contrario).

### Flujo principal
1. U-01 pide al agente cargar el CSV de tareas, indicando la ruta.
2. El agente llama a `cargar_tareas` con la ruta.
3. El servidor abre el archivo en la ruta indicada.
4. El servidor valida el **formato**: columnas requeridas presentes, separador, codificación y formato de fecha.
5. El servidor valida **fila por fila**: valores de estado y prioridad dentro de los conjuntos válidos, fecha parseable.
6. El servidor construye la colección de tareas en memoria y descarta filas inválidas (o aborta, ver CU-09).
7. El servidor devuelve un resultado de carga: cantidad de tareas leídas, cantidad descartadas y advertencias.
8. El agente informa a U-01 que las tareas quedaron cargadas.

### Excepciones

| ID | Condición | Respuesta del sistema |
|----|-----------|-----------------------|
| CU-03-E1 | El archivo está vacío (0 tareas) | El servidor devuelve una carga exitosa con 0 tareas y una advertencia explícita. Las demás herramientas responderán "sin datos". |
| CU-03-E2 | El archivo tiene tareas pero ninguna en horizonte de "próximas entregas" | Carga exitosa; se informa que no hay entregas próximas en el horizonte por defecto. |
| CU-03-E3 | El CSV contiene filas duplicadas (mismo título+responsable) | El servidor informa la cantidad de duplicados y conserva **la primera** aparición de cada duplicado (DEC-10). |

### Postcondiciones
- **Exitosa:** existe, en memoria de la sesión, una colección de tareas lista para ser consultada por H-02 a H-06.
- **Fallida (por CU-09 / CU-10):** no se carga ninguna colección; las herramientas de informe devolverán "no hay tareas cargadas".

---

## CU-04 — Generar informe completo

**Actor principal:** U-02 Agente (a petición de U-01)
**Participantes:** U-01 Humano, el servidor TaskReporter.
**Herramienta:** H-02 `informe_completo`.

### Precondiciones
- Hay sesión activa (CU-01).
- Se cargó al menos un CSV en la sesión (CU-03 exitoso).

### Flujo principal
1. U-01 pide al agente un informe general de las tareas.
2. El agente llama a `informe_completo` (sin parámetros de filtro).
3. El servidor calcula sobre la colección cargada:
   - **Tareas por estado** (conteo por cada valor de la columna `estado`).
   - **Tareas vencidas** (no completadas con `fecha_limite` < hoy).
   - **Carga por responsable** (conteo de tareas agrupado por `responsable`).
   - **Próximas entregas** (tareas con `fecha_limite` dentro del horizonte por defecto).
4. El servidor devuelve un objeto `Informe` con las 4 secciones.
5. El agente presenta el informe a U-01 en lenguaje natural.

### Excepciones

| ID | Condición | Respuesta del sistema |
|----|-----------|-----------------------|
| CU-04-E1 | No hay tareas cargadas en la sesión | El servidor responde con el código `sin_datos` y el mensaje "No hay tareas cargadas. Ejecute primero cargar_tareas." No calcula nada. |
| CU-04-E2 | Todas las tareas están completadas | El informe se devuelve normalmente; la sección de vencidas viene vacía y se indica explícitamente. |

### Postcondiciones
- **Exitosa:** U-01 recibe un informe con las 4 métricas coherentes con el CSV cargado.
- **Fallida (sin datos):** no hay informe; U-01 es instruido a cargar un CSV primero.

---

## CU-05 — Generar informe filtrado por responsable

**Actor principal:** U-02 Agente (a petición de U-01)
**Participantes:** U-01 Humano, el servidor TaskReporter.
**Herramienta:** H-03 `informe_por_responsable`.

### Precondiciones
- Hay sesión activa y tareas cargadas (CU-03 exitoso).
- U-01 nombra al responsable por el que quiere filtrar.

### Flujo principal
1. U-01 pide al agente la carga de un responsable específico.
2. El agente llama a `informe_por_responsable` con el nombre del responsable.
3. El servidor filtra la colección cargada por coincidencia de `responsable`.
4. El servidor calcula, sobre ese subconjunto, las métricas aplicables (por estado, vencidas, próximas entregas).
5. El servidor devuelve un `Informe` acotado a ese responsable, más el total de tareas de ese responsable.
6. El agente presenta el resultado a U-01.

### Excepciones

| ID | Condición | Respuesta del sistema |
|----|-----------|-----------------------|
| CU-05-E1 | El responsable indicado no tiene tareas | El servidor devuelve un informe vacío con conteo 0 y el mensaje "El responsable no tiene tareas asignadas". No es un error. |
| CU-05-E2 | El nombre del responsable es ambiguo (coincide con más de uno por mayúsculas/acentos) | La coincidencia es **normalizada** (sin distinguir mayúsculas ni acentos, con trim de espacios) (DEC-13). "Maria", "MARÍA" y " maria " son el mismo responsable. |

### Postcondiciones
- **Exitosa:** U-01 recibe las métricas del subconjunto de ese responsable.
- **Sin coincidencias:** U-01 recibe un informe explícitamente vacío, no un error.

---

## CU-06 — Detectar tareas vencidas

**Actor principal:** U-02 Agente (a petición de U-01)
**Participantes:** U-01 Humano, el servidor TaskReporter.
**Herramienta:** H-04 `detectar_vencidas`.

### Precondiciones
- Hay sesión activa y tareas cargadas (CU-03 exitoso).

### Flujo principal
1. U-01 pregunta al agente qué tareas están vencidas.
2. El agente llama a `detectar_vencidas`.
3. El servidor identifica las tareas **no completadas** cuya `fecha_limite` es estrictamente anterior a "hoy".
4. El servidor devuelve la lista de vencidas con sus datos y el total.
5. El agente presenta las vencidas a U-01.

### Excepciones

| ID | Condición | Respuesta del sistema |
|----|-----------|-----------------------|
| CU-06-E1 | No hay tareas vencidas | El servidor devuelve lista vacía y total 0 con mensaje explícito "Ninguna tarea está vencida". No es un error. |
| CU-06-E2 | Una tarea vencida está marcada como `completada` | Esa tarea **no** se lista como vencida (regla B-03). Se descarta del cálculo. |
| CU-06-E3 | Una tarea tiene `fecha_limite` igual a "hoy" | Esa tarea **no** se considera vencida (la regla usa "estrictamente anterior"). Se lista solo si cae en próximas entregas (CU-07). |

### Postcondiciones
- **Exitosa:** U-01 conoce el conjunto exacto de tareas vencidas al momento de la consulta.

---

## CU-07 — Consultar próximas entregas

**Actor principal:** U-02 Agente (a petición de U-01)
**Participantes:** U-01 Humano, el servidor TaskReporter.
**Herramienta:** H-05 `proximas_entregas`.

### Precondiciones
- Hay sesión activa y tareas cargadas (CU-03 exitoso).
- U-01 define (o acepta por defecto) el horizonte en días.

### Flujo principal
1. U-01 pregunta al agente qué se entrega en los próximos N días.
2. El agente llama a `proximas_entregas` con el horizonte (o usa el valor por defecto de 7 días, DEC-15).
3. El servidor selecciona las tareas cuya `fecha_limite` está entre "hoy" (inclusive) y "hoy + N días" (inclusive).
4. El servidor devuelve la lista ordenada por `fecha_limite` ascendente, con sus datos y el total.
5. El agente presenta las próximas entregas a U-01.

### Excepciones

| ID | Condición | Respuesta del sistema |
|----|-----------|-----------------------|
| CU-07-E1 | No hay entregas dentro del horizonte | El servidor devuelve lista vacía y total 0 con mensaje "No hay entregas en el horizonte indicado". No es un error. |
| CU-07-E2 | El horizonte recibido no es un número positivo | El servidor rechaza la llamada con el código `parametro_invalido`. |
| CU-07-E3 | Una tarea dentro del horizonte ya está `completada` | Se **excluye** del listado: una tarea entregada no es una "próxima entrega" (DEC-14). |

### Postcondiciones
- **Exitosa:** U-01 recibe las próximas entregas ordenadas por fecha.

---

## CU-08 — Solicitar informe por rango de fechas

**Actor principal:** U-02 Agente (a petición de U-01)
**Participantes:** U-01 Humano, el servidor TaskReporter.
**Herramienta:** H-06 `informe_rango_fechas`.

### Precondiciones
- Hay sesión activa y tareas cargadas (CU-03 exitoso).
- U-01 indica una fecha de inicio y una fecha de fin (ambas en `AAAA-MM-DD`).

### Flujo principal
1. U-01 pide al agente un informe de un periodo.
2. El agente llama a `informe_rango_fechas` con `fecha_inicio` y `fecha_fin`.
3. El servidor selecciona las tareas cuya `fecha_limite` cae dentro del rango, ambos extremos inclusive.
4. El servidor calcula las métricas sobre ese subconjunto (por estado, vencidas, carga por responsable).
5. El servidor devuelve un `Informe` acotado al rango, con el total de tareas en el periodo.
6. El agente presenta el informe a U-01.

### Excepciones

| ID | Condición | Respuesta del sistema |
|----|-----------|-----------------------|
| CU-08-E1 | `fecha_inicio` es posterior a `fecha_fin` | El servidor rechaza la llamada con el código `rango_invalido`. |
| CU-08-E2 | Ninguna tarea cae dentro del rango | El servidor devuelve un informe vacío con total 0 y mensaje "No hay tareas en el rango indicado". No es un error. |
| CU-08-E3 | Una de las fechas no es parseable | El servidor rechaza la llamada con el código `fecha_invalida`, nombrando el valor rechazado. |

### Postcondiciones
- **Exitosa:** U-01 recibe las métricas del periodo consultado.

---

## CU-09 — Manejar un CSV con formato inválido

**Actor principal:** U-02 Agente
**Participantes:** U-01 Humano, el servidor TaskReporter.
**Herramienta:** H-01 `cargar_tareas` (rama de validación fallida).

### Precondiciones
- Hay sesión activa (CU-01).
- U-01 indicó una ruta que sí corresponde a un archivo legible (si no, ver CU-10).

### Flujo principal
1. U-01 pide cargar un CSV; el agente llama a `cargar_tareas`.
2. El servidor detecta que el archivo **no cumple el formato requerido**.
3. El servidor **no** carga ninguna colección en modo estricto; en modo tolerante (por defecto, DEC-09) carga solo las filas válidas.
4. El servidor devuelve un error identificando **qué** falló y, si aplica, en qué fila o columna.
5. El agente traduce el error a U-01 en lenguaje claro, sin traza técnica.

### Excepciones

| ID | Condición | Respuesta del sistema |
|----|-----------|-----------------------|
| CU-09-E1 | Faltan columnas requeridas | Error `columnas_faltantes`, nombrando cada columna ausente. |
| CU-09-E2 | Una fila tiene un valor de `estado` fuera del conjunto válido | Por defecto **tolerante** (DEC-09): se descarta solo la fila inválida y se advierte. En modo `estricto` se rechaza todo el archivo con `filas_invalidas`. |
| CU-09-E3 | Una fila tiene una `fecha_limite` no parseable | Igual que CU-09-E2: tolerante por defecto, estricto opcional (DEC-09). |
| CU-09-E4 | Una fila tiene un valor de `prioridad` fuera del conjunto válido | Política tolerante por defecto, ídem (DEC-09). |
| CU-09-E5 | El archivo no está en la codificación esperada (no es UTF-8 legible) | Error `codificacion_invalida`. |

### Postcondiciones
- **Exitosa (tolerante):** se cargan solo las filas válidas y se informan las descartadas.
- **Fallida (estricta):** no se carga ninguna colección; las herramientas de informe responderán "no hay tareas cargadas".

---

## CU-10 — Manejar un archivo inexistente o ilegible

**Actor principal:** U-02 Agente
**Participantes:** U-01 Humano, el servidor TaskReporter.
**Herramienta:** H-01 `cargar_tareas` (rama de apertura fallida).

### Precondiciones
- Hay sesión activa (CU-01).
- U-01 indicó una ruta (puede haberse equivocado).

### Flujo principal
1. U-01 pide cargar un CSV; el agente llama a `cargar_tareas` con la ruta.
2. El servidor intenta abrir el archivo y **no puede** (no existe, es un directorio, o los permisos lo impiden).
3. El servidor devuelve un error que **no filtra información sensible** del sistema.
4. El agente informa a U-01 que el archivo no pudo abrirse y sugiere verificar la ruta.

### Excepciones

| ID | Condición | Respuesta del sistema |
|----|-----------|-----------------------|
| CU-10-E1 | La ruta no corresponde a un archivo existente | Error `archivo_no_encontrado`. |
| CU-10-E2 | La ruta corresponde a un directorio, no a un archivo | Error `no_es_archivo`. |
| CU-10-E3 | El archivo existe pero el proceso no tiene permiso de lectura | Error `acceso_denegado`, sin revelar detalles internos. |

### Postcondiciones
- **Fallida (siempre):** no se carga ninguna colección; se informa a U-01 la causa de alto nivel.

---
---

# Plan de pruebas

> **Alcance:** casos de prueba en tablas (entrada, resultado esperado, tipo de prueba). Sin código. Cada caso referencia el requisito y/o caso de uso que valida.

## Convenciones de prueba

| Tipo de prueba | Definición |
|----------------|------------|
| **Unitaria** | Valida una responsabilidad aislada (validador, cálculo). |
| **Integración** | Valida el flujo entre componentes (carga → cálculo). |
| **Funcional (CU)** | Valida un escenario completo del usuario/agente. |
| **Límite** | Valida bordes (fechas iguales a hoy, horizontes, extremos de rango). |
| **Error** | Valida comportamiento ante entradas inválidas. |
| **Seguridad** | Valida aislamiento de archivos y no exposición de datos. |

## Carga y validación (H-01)

| ID | Entrada | Resultado esperado | Tipo | Valida |
|----|---------|--------------------|------|--------|
| CP-01 | CSV válido con 5 filas correctas | `total_cargadas = 5`, `exitosa` | Funcional | RF-02 / CU-03 |
| CP-02 | CSV con solo encabezado (0 filas) | `exitosa`, `total_cargadas = 0`, advertencia | Límite | CU-03-E1 |
| CP-03 | CSV sin columna `fecha_limite` | `columnas_faltantes` nombrando `fecha_limite` | Error | RF-08 / CU-09-E1 |
| CP-04 | CSV sin columnas `estado` ni `prioridad` | `columnas_faltantes` nombrando ambas | Error | RF-08 / CU-09-E1 |
| CP-05 | CSV con estado inválido (modo estricto) | `filas_invalidas` | Error | CU-09-E2 |
| CP-06 | CSV con estado inválido (modo tolerante) | Se descarta la fila; `total_descartadas = 1` | Funcional | CU-09-E2 |
| CP-07 | CSV con fecha no parseable | Error o descarte, según modo | Error | CU-09-E3 |
| CP-08 | CSV con prioridad fuera de conjunto | Error o descarte según modo | Error | CU-09-E4 |
| CP-09 | CSV en codificación no UTF-8 | `codificacion_invalida` | Error | CU-09-E5 |
| CP-10 | CSV con 2 filas duplicadas | Advertencia con cantidad de duplicados | Límite | CU-03-E3 |
| CP-11 | CSV con columna extra no requerida | Se ignora con advertencia; no es error (DEC-02) | Límite | DEC-02 |

## Archivo y seguridad (H-01 / acceso a disco)

| ID | Entrada | Resultado esperado | Tipo | Valida |
|----|---------|--------------------|------|--------|
| CP-12 | Ruta a archivo inexistente | `archivo_no_encontrado` | Error | RF-09 / CU-10-E1 |
| CP-13 | Ruta a un directorio | `no_es_archivo` | Error | CU-10-E2 |
| CP-14 | Archivo sin permiso de lectura | `acceso_denegado`, sin traza interna | Seguridad | CU-10-E3 |
| CP-15 | Ruta con `..` hacia otra carpeta | Se usa la ruta literal indicada (DEC-23); no se lee ningún archivo no indicado | Seguridad | RNF-02 |
| CP-16 | Hash del CSV antes y después de la sesión | Hash idéntico | Seguridad | RNF-10 |
| CP-17 | Respuesta de error | No contiene ruta del sistema ni traza | Seguridad | RNF-09 |

## Cálculo de informes (H-02 a H-06)

| ID | Entrada | Resultado esperado | Tipo | Valida |
|----|---------|--------------------|------|--------|
| CP-18 | CSV mixto → `informe_completo` | Suma por estado = `total_tareas` | Funcional | RF-03, RF-10 |
| CP-19 | CSV mixto → `informe_completo` | Suma por responsable = `total_tareas` | Funcional | RF-11 |
| CP-20 | `informe_completo` sin cargar | `sin_datos` | Error | RF-16 / CU-04-E1 |
| CP-21 | Todas las tareas completadas | `vencidas` en 0, resto calculado | Límite | CU-04-E2 |
| CP-22 | `detectar_vencidas` con vencidas exactas | Lista coincide con cálculo manual | Funcional | RF-05 |
| CP-23 | Sin vencidas | Total 0, mensaje explícito | Límite | CU-06-E1 |
| CP-24 | Tarea `completada` con fecha pasada | **No** aparece como vencida | Límite | RF-13 / CU-06-E2 |
| CP-25 | Tarea con `fecha_limite` = hoy (fecha inyectada) | **No** es vencida | Límite | RF-14 / CU-06-E3 |
| CP-26 | `informe_por_responsable` con K tareas | `total_responsable = K` | Funcional | RF-04 |
| CP-27 | `informe_por_responsable` con responsable inexistente | Total 0, sin error | Funcional | RF-15 / CU-05-E1 |
| CP-28 | `informe_por_responsable` con `responsable` vacío | `responsable_vacio` | Error | contrato H-03 |
| CP-29 | `proximas_entregas` con horizonte N | Lista exacta en [hoy, hoy+N] | Funcional | RF-06 |
| CP-30 | `proximas_entregas` sin entregas en horizonte | Total 0, mensaje | Límite | CU-07-E1 |
| CP-31 | `proximas_entregas` con horizonte 0 o negativo | `parametro_invalido` | Error | CU-07-E2 |
| CP-32 | `informe_rango_fechas` con tarea en `fecha_inicio` | **Sí** se incluye | Límite | RF-07 |
| CP-33 | `informe_rango_fechas` con tarea en `fecha_fin` | **Sí** se incluye | Límite | RF-07 |
| CP-34 | `informe_rango_fechas` con `inicio` > `fin` | `rango_invalido` | Error | CU-08-E1 |
| CP-35 | `informe_rango_fechas` con fecha no parseable | `fecha_invalida` nombrando el valor | Error | CU-08-E3 |
| CP-36 | `informe_rango_fechas` con rango vacío | Total 0, mensaje | Límite | CU-08-E2 |

## Trazabilidad y contrato

| ID | Entrada | Resultado esperado | Tipo | Valida |
|----|---------|--------------------|------|--------|
| CP-37 | Listar catálogo de herramientas | H-01 a H-06 presentes | Funcional | RF-01 / CU-02 |
| CP-38 | Revisar respuestas de informe | Todas tienen `fecha_referencia` | Funcional | RF-12 |
| CP-39 | Reiniciar el servidor | La colección quedó descartada | Funcional | RNF-11 |
| CP-40 | Ejecutar con red deshabilitada | Funciona normalmente | Funcional | RNF-05 |

---
---

# Demo de 3 minutos

> **Objetivo:** guion conceptual que muestre un flujo completo con el agente. Describe qué se ve y qué se dice, sin comandos ni código.

## Contexto

| Elemento | Valor |
|----------|-------|
| Duración | 3 minutos |
| Audiencia | evaluadores técnicos / reclutadores |
| Escenario | un equipo gestiona tareas en un CSV; se quiere responder preguntas sin abrir la planilla |
| Actores visibles | el usuario (narrador) y el agente de IA en pantalla |
| Agente en pantalla | **OpenCode** conectado al servidor TaskReporter por MCP (stdio) |
| Dato de prueba | **`datos/tareas_ejemplo.csv`**: 10 tareas con los 3 estados, 5 responsables (incluido uno vacío), fechas pasadas (vencidas), próximas y futuras |
| Verificación ejecutable | `demo/demo.py` recorre este guion con el cliente oficial de MCP contra un servidor en proceso real; `--sin-pausas` permite verificarla automáticamente |

## Guion minuto a minuto

### 0:00–0:50 — Planteo y conexión
**Se muestra:** el CSV de tareas brevemente, luego la ventana del agente.
**Se dice:** "Este es el archivo de tareas de nuestro equipo: título, responsable, estado, fecha límite y prioridad. En vez de contar a mano, conectamos un servidor MCP que lee este archivo y calcula las métricas. El agente lo usa como una herramienta más."
**Acción:** el agente conecta con TaskReporter y lista las herramientas.
**Clave:** mostrar que el agente reconoce las 6 herramientas sin programar nada.

### 0:50–1:40 — Carga del CSV
**Se muestra:** la confirmación de carga con el total de tareas.
**Se dice:** "Le pedimos al agente que cargue nuestro archivo. El servidor valida que estén las cinco columnas que las fechas se entiendan, y nos confirma cuántas tareas leyó."
**Acción:** el usuario pide cargar el CSV; el agente invoca la carga y muestra el resultado.
**Clave:** la validación es automática; si algo fallara, lo diría con un mensaje claro.

### 1:40–2:20 — Informe completo en lenguaje natural
**Se muestra:** el agente respondiendo una pregunta común.
**Se dice:** "Ahora la pregunta real: '¿cómo vamos con las tareas?'. El agente la interpreta, llama al informe completo y nos devuelve las cuatro métricas: cuántas por estado, cuántas vencidas, cuánta carga por responsable y qué se entrega pronto."
**Acción:** el usuario pregunta en lenguaje natural; el agente responde con el informe.
**Clave:** el usuario no escribió ningún parámetro; el agente resolvió la intención.

### 2:20–2:50 — Filtro por responsable
**Se muestra:** una segunda pregunta, más específica.
**Se dice:** "Y si queremos ver solo a una persona: '¿cuánto tiene María?'. El agente filtra por responsable y nos da su carga y sus vencidas."
**Acción:** el usuario pregunta por un responsable; el agente responde con el informe filtrado.
**Clave:** el mismo servidor responde preguntas distintas sin reconfigurar nada.

### 2:50–3:00 — Cierre
**Se dice:** "En resumen: un CSV, un servidor MCP y un agente que responde preguntas en lenguaje natural con métricas correctas. Sin base de datos, sin servicios externos, todo local."

## Reserva para imprevistos

| Riesgo de la demo | Contingencia |
|-------------------|--------------|
| El agente tarda en responder | Tener la carga precargada; narrar la pausa explicando la validación. |
| Falla la conexión con el servidor | Mostrar el mensaje de error claro (eso también es demostrar calidad). |
| Preguntan por un caso no previsto | Explicar el comportamiento según `contrato_herramientas.md`. |

---
---

## Pendientes del documento

Los puntos que antes figuraban como `[DEFINIR]` están **resueltos** en `decisiones.md` (DEC-01 a DEC-26). Los pendientes de este documento también quedaron **resueltos**:

- **CSV de prueba de la demo:** definido como `datos/tareas_ejemplo.csv` (10 tareas con estados, responsables y fechas distribuidas para cubrir vencidas, próximas entregas y agrupación de responsables).
- **Agente de IA en pantalla:** OpenCode, conectado al servidor por MCP (stdio).
- **Confirmación de U-03 sobre el formato:** confirmado el 2026-10-17 que las decisiones DEC-01 a DEC-08 cubren el CSV real del equipo.
