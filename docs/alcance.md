# 1. Alcance del proyecto — TaskReporter MCP

> **Versión del documento:** 1.2
> **Estado:** borrador para revisión
> **Fecha:** 2026-10-11
> **Estructura:** objetivo · características principales · requisitos funcionales · requisitos no funcionales · restricciones · comportamiento del sistema · usuarios · supuestos · criterios de éxito · riesgos · decisiones pendientes

---

## 1.1 Objetivo

**TaskReporter MCP** es un servidor que implementa el *Model Context Protocol* (MCP) y expone herramientas a un agente de IA para automatizar la lectura de un archivo CSV de tareas y la generación de informes con métricas.

El problema que resuelve: un equipo pequeño guarda sus tareas en un CSV (una fila por tarea) y quiere obtener respuestas como *"¿cuántas tareas vencidas tenemos?"* o *"¿cuál es la carga de María?"* sin abrir una planilla ni calcular a mano. El agente de IA interpreta la pregunta del usuario en lenguaje natural, llama a la herramienta MCP correspondiente y devuelve el resultado calculado.

**Valor central de la versión 1:** convertir un CSV de tareas en respuestas automáticas, correctas y trazables, sin depender de servicios externos.

---

## 1.2 Características principales

### Incluidas en la V1

| ID | Característica | Descripción | Herramienta | Caso de uso |
|----|----------------|-------------|-------------|-------------|
| C-01 | Exposición vía MCP | El servidor publica un catálogo de herramientas que el agente consume | (protocolo) | CU-02 |
| C-02 | Carga y validación de CSV | Lee un CSV de la ruta indicada y valida formato y filas | H-01 | CU-03 |
| C-03 | Informe completo | Devuelve las 4 métricas: por estado, vencidas, carga por responsable, próximas entregas | H-02 | CU-04 |
| C-04 | Informe por responsable | Filtra las métricas por un responsable específico | H-03 | CU-05 |
| C-05 | Detección de vencidas | Identifica tareas no completadas con fecha pasada | H-04 | CU-06 |
| C-06 | Próximas entregas | Lista entregas dentro de un horizonte de días | H-05 | CU-07 |
| C-07 | Informe por rango de fechas | Acota las métricas a un periodo | H-06 | CU-08 |
| C-08 | Manejo de errores claros | Ante CSV inválido o archivo inexistente, informa la causa específica | H-01 | CU-09, CU-10 |

### Excluidas de la V1

| ID | Excluida | Justificación |
|----|----------|---------------|
| X-01 | Crear, editar o borrar tareas | La V1 es de **solo lectura**. Evita pérdida de datos. |
| X-02 | Modificar el CSV original | El servidor nunca escribe (restricción R-07). |
| X-03 | Bases de datos o APIs externas | Restricción R-04: ejecución local sin red. |
| X-04 | Autenticación / múltiples sesiones | La V1 asume un usuario local de confianza. |
| X-05 | Exportar a PDF/Excel | La V1 devuelve resultados estructurados; el agente presenta. |
| X-06 | Notificaciones programadas | No aplica a un servidor bajo demanda. |
| X-07 | Configuración editable desde el agente | La configuración es estática, definida por U-03. |

---

## 1.3 Requisitos funcionales

> Convención: cada requisito tiene prioridad (MoSCoW: **M**ust / **S**hould / **C**ould) y un criterio de aceptación verificable. Cada uno referencia el caso de uso que lo origina. Las herramientas están detalladas en `contrato_herramientas.md`.

| ID | Requisito | Prioridad | Origen (CU) | Criterio de aceptación verificable |
|----|-----------|-----------|-------------|-------------------------------------|
| RF-01 | El servidor debe exponerse vía MCP y publicar su catálogo de herramientas | **M** | CU-01, CU-02 | Al iniciar la sesión, el agente recibe las herramientas H-01 a H-06 en el catálogo. |
| RF-02 | `cargar_tareas` debe leer un CSV de la ruta indicada y construir la colección de tareas | **M** | CU-03 | Dado un CSV válido de N filas, el resultado reporta `total_cargadas = N`. |
| RF-03 | `informe_completo` debe devolver las 4 métricas (por estado, vencidas, carga por responsable, próximas entregas) | **M** | CU-04 | El resultado contiene las 4 secciones presentes y no vacías de estructura. |
| RF-04 | `informe_por_responsable` debe filtrar las tareas por el responsable indicado | **M** | CU-05 | Para un responsable con K tareas, `total_responsable = K`. |
| RF-05 | `detectar_vencidas` debe listar las tareas no completadas con `fecha_limite` < hoy | **M** | CU-06 | Coincide exactamente con el cálculo manual de vencidas sobre el mismo CSV. |
| RF-06 | `proximas_entregas` debe listar tareas con `fecha_limite` dentro del horizonte (ambos extremos inclusive) | **S** | CU-07 | Con horizonte N, lista exactamente las tareas cuya fecha está en [hoy, hoy+N]. |
| RF-07 | `informe_rango_fechas` debe filtrar por `fecha_limite` dentro de `[inicio, fin]`, extremos inclusive | **S** | CU-08 | Coincide con el cálculo manual del rango. |
| RF-08 | Ante un CSV con columnas faltantes, `cargar_tareas` debe devolver `columnas_faltantes` nombrando cada columna ausente | **M** | CU-09-E1 | El mensaje lista exactamente las columnas faltantes. |
| RF-09 | Ante una ruta inexistente, `cargar_tareas` debe devolver `archivo_no_encontrado` | **M** | CU-10-E1 | El resultado es el código `archivo_no_encontrado` con mensaje claro. |
| RF-10 | El informe debe incluir el conteo de tareas agrupadas por `estado` | **M** | CU-04 | La suma de tareas por estado coincide con `total_tareas`. |
| RF-11 | El informe debe incluir la carga agrupada por `responsable` | **M** | CU-04 | La suma por responsable coincide con `total_tareas`. |
| RF-12 | El informe debe devolver `fecha_referencia` (la fecha usada como "hoy") | **S** | CU-04, CU-06 | El campo está presente en cada informe. |
| RF-13 | "Vencida" se calcula, no se lee: excluye tareas `completadas` | **M** | CU-06-E2 | Una tarea `completada` con fecha pasada **no** aparece como vencida. |
| RF-14 | Una tarea con `fecha_limite` = hoy **no** se considera vencida | **M** | CU-06-E3 | Verificable con fecha de prueba inyectada. |
| RF-15 | Un responsable sin tareas devuelve un informe en 0, no un error | **S** | CU-05-E1 | `total_responsable = 0` y sin código de error. |
| RF-16 | Una herramienta sin tareas cargadas debe devolver `sin_datos` | **M** | CU-04-E1 | Invocar H-02 sin cargar produce `sin_datos`. |

*(**M** = Must · **S** = Should · **C** = Could)*

---

## 1.4 Requisitos no funcionales

### Seguridad

| ID | Requisito | Prioridad | Criterio de aceptación verificable |
|----|-----------|-----------|-------------------------------------|
| RNF-02 | El servidor **no** debe leer ni actuar sobre archivos distintos al indicado en `cargar_tareas` | **M** | Revisión de código: la única ruta de acceso a disco está confinada en la carga. Ninguna herramienta de informe abre archivos. |
| RNF-03 | El servidor **no** debe exponer datos que el usuario no haya cargado | **M** | Ninguna respuesta contiene rutas ajenas, contenido de archivos no cargados ni metadatos del sistema. |
| RNF-08 | El servidor **no** debe ejecutar comandos del sistema ni acceder a la red | **M** | No hay llamadas a red ni ejecución de subprocesos en el código. |
| RNF-09 | Los mensajes de error **no** deben filtrar detalles internos (trazas, rutas del sistema) | **M** | Cada error de `cargar_tareas` entrega un código de alto nivel, no una traza. |

### Rendimiento

| ID | Requisito | Prioridad | Criterio de aceptación verificable |
|----|-----------|-----------|-------------------------------------|
| RNF-04 | El informe debe devolverse en menos de 2 segundos para archivos de hasta 10.000 filas **[DEFINIR]** | **S** | Medición de tiempo sobre un CSV de prueba de 10.000 filas. |
| RNF-07 | El servidor debe operar con un consumo de memoria acotado al tamaño del archivo cargado | **C** | Sin crecimiento sostenido entre llamadas consecutivas. |

### Usabilidad / Operación

| ID | Requisito | Prioridad | Criterio de aceptación verificable |
|----|-----------|-----------|-------------------------------------|
| RNF-05 | El servidor debe ejecutarse localmente, sin servicios externos ni red | **M** | Funciona con la interfaz de red deshabilitada. |
| RNF-06 | Todos los mensajes al usuario deben estar en español | **M** | Revisión de códigos y mensajes: ninguno en otro idioma. |
| RNF-10 | El servidor **no** debe modificar el archivo CSV original | **M** | El hash del archivo es idéntico antes y después de la sesión. |
| RNF-11 | La colección debe descartarse al cerrar la sesión (no hay persistencia) | **S** | Reiniciar el servidor deja la memoria sin datos. |
| RNF-12 | Las respuestas deben ser estructuradas, no texto libre crudo | **M** | Cada herramienta devuelve un objeto de resultado con campos fijos. |

---

## 1.5 Restricciones

| ID | Restricción | Detalle |
|----|-------------|---------|
| R-01 | Protocolo | Comunicación **exclusivamente** vía MCP. Sin HTTP, CLI ni otra interfaz. |
| R-02 | Lenguaje | Python |
| R-03 | Dependencias | SDK oficial de MCP y biblioteca estándar. Toda dependencia adicional debe justificarse. **[DEFINIR]** lista cerrada. |
| R-04 | Ejecución | Local, en la máquina del usuario. Sin llamadas a servicios externos (sin red). |
| R-05 | Persistencia | Sin base de datos. El estado en memoria vive solo durante la sesión. |
| R-06 | Seguridad | El servidor solo lee el archivo indicado en `cargar_tareas`. No accede a otras rutas ni a la red. |
| R-07 | Escritura | El servidor **nunca** escribe, modifica ni borra archivos. |
| R-08 | Idioma | Mensajes al usuario en español. |

---

## 1.6 Comportamiento del sistema

Describe cómo se espera que se comporte el sistema en conjunto, sin entrar en la lógica de cada herramienta (eso está en `contrato_herramientas.md`).

| ID | Comportamiento | Regla |
|----|----------------|-------|
| B-01 | **Solo lectura** | El sistema solo lee el CSV indicado; jamás lo modifica ni escribe otro archivo. |
| B-02 | **Estado volátil** | La colección de tareas vive en memoria de la sesión y se descarta al cerrar. |
| B-03 | **"Vencida" es derivada** | No se lee del CSV: se calcula como `estado != completada` **y** `fecha_limite < hoy`. |
| B-04 | **"Hoy" como referencia** | Las comparaciones de fecha usan la fecha local del sistema al momento de la consulta **[DEFINIR]** si debe ser inyectable. |
| B-05 | **Validación primero** | H-01 valida formato y filas antes de cargar; si falla, no se carga la colección (o se descartan solo las filas inválidas, según política **[DEFINIR]**). |
| B-06 | **Errores estructurados** | Cada fallo devuelve un código de alto nivel y un mensaje en español, sin trazas técnicas. |
| B-07 | **Sin datos ≠ error** | Un informe sobre un conjunto vacío (responsable sin tareas, rango vacío, sin vencidas) devuelve un resultado en 0, no un error. |
| B-08 | **Un solo punto de disco** | Solo la carga (H-01) accede al sistema de archivos; los informes operan sobre lo ya cargado. |

---

## 1.7 Usuarios

| ID | Usuario | Rol | Interacción principal |
|----|---------|-----|-----------------------|
| U-01 | Usuario humano | Configura el servidor y conversa con el agente | Escribe preguntas en lenguaje natural; provee la ruta del CSV. |
| U-02 | Agente de IA | Consumidor de las herramientas MCP | Interpreta la pregunta, lista y llama a las herramientas, presenta el resultado. |
| U-03 | Administrador del proyecto | Mantiene el archivo de tareas | Crea/edita el CSV (fuera del servidor) y define la configuración de arranque. |

> **Nota de diseño:** U-03 actúa **fuera** del sistema TaskReporter. El servidor solo **lee** el archivo que U-01 indica; nunca lo administra ni lo modifica.

---

## 1.8 Supuestos

| ID | Supuesto | Valor asumido | Estado |
|----|----------|---------------|--------|
| S-01 | Formato del CSV | Filas con las columnas `titulo`, `responsable`, `estado`, `fecha_limite`, `prioridad` | **[DEFINIR]** ¿Se aceptan columnas extra u otro orden? |
| S-02 | Separador de campos | Coma `,` | **[DEFINIR]** ¿También punto y coma `;`? |
| S-03 | Codificación | UTF-8 (con o sin BOM) | Asumido |
| S-04 | Formato de fecha | `AAAA-MM-DD` (ISO 8601) | **[DEFINIR]** ¿Se acepta `AAAA-MM-DD HH:MM`? |
| S-05 | Fecha de referencia ("hoy") | Fecha local del sistema al momento de la consulta | Asumido |
| S-06 | Estados válidos | `pendiente`, `en_curso`, `completada` | **[DEFINIR]** ¿Lista exacta de estados? |
| S-07 | Prioridades válidas | `alta`, `media`, `baja` | **[DEFINIR]** ¿Lista exacta de prioridades? |
| S-08 | "Vencida" es un estado derivado | Tarea **no completada** cuya `fecha_limite` es anterior a "hoy" | Asumido (ver B-03) |
| S-09 | Idioma de los mensajes | Español | Asumido |
| S-10 | Tamaño máximo del archivo | 5 MB / 10.000 filas | **[DEFINIR]** ¿Cuál es el límite aceptable? |

---

## 1.9 Criterios de éxito de la versión 1

La V1 se considera exitosa si se cumple **todos** estos criterios, verificables:

| ID | Criterio de éxito | Verificación |
|----|-------------------|--------------|
| CE-01 | El agente puede listar las 6 herramientas sin error | El catálogo devuelto contiene H-01 a H-06. |
| CE-02 | Dado un CSV válido, `cargar_tareas` confirma la cantidad de tareas leídas | El conteo coincide con las filas del archivo. |
| CE-03 | `informe_completo` devuelve las 4 métricas pedidas | Estado, vencidas, carga por responsable y próximas entregas presentes. |
| CE-04 | Los números del informe coinciden con un cálculo manual sobre el mismo CSV | Coincidencia exacta en una planilla de prueba. |
| CE-05 | Un CSV inexistente produce un error claro y específico (no una traza técnica) | Se muestra el mensaje de CU-10-E1. |
| CE-06 | Un CSV con columnas faltantes produce un error claro que nombra la columna | Se muestra el mensaje de CU-09-E1. |
| CE-07 | El servidor no modifica el archivo CSV original | El hash del archivo es idéntico antes y después de la sesión. |
| CE-08 | El servidor no lee ninguna ruta distinta a la indicada | Verificación por revisión de código y traza de accesos. |
| CE-09 | Todas las respuestas son estructuradas (no texto libre crudo) | Cada herramienta devuelve un objeto de resultado. |

---

## 1.10 Riesgos

| ID | Riesgo | Impacto | Probabilidad | Mitigación |
|----|--------|---------|--------------|------------|
| RIES-01 | La regla de "vencida" se malinterpreta y el informe muestra vencidas incorrectas | Alto | Media | Regla escrita y testeada (RF-13, RF-14); pruebas CP-24 y CP-25 con fecha inyectada. |
| RIES-02 | El CSV del usuario real no coincide con el formato asumido (columnas, separador, fecha) | Alto | Alta | Validación estricta en H-01 con mensajes que nombren el problema exacto; política de tolerancia `[DEFINIR]`. |
| RIES-03 | Responsables escritos distinto (mayúsculas/acentos) parten la carga por responsable en dos grupos | Medio | Alta | Definir y documentar la política de coincidencia (CU-05-E2). |
| RIES-04 | Archivos grandes exceden el rendimiento esperado | Medio | Baja | Fijar y medir el límite (RNF-04). |
| RIES-05 | El agente invoca mal los parámetros (ruta, fechas) y el usuario ve errores crípticos | Medio | Media | Mensajes de error en español, sin trazas (RNF-06, RNF-09); pruebas CP-17. |
| RIES-06 | El servidor, por error de diseño, lee archivos fuera de la ruta indicada | Alto | Baja | Aislar el acceso al disco en un solo punto (RNF-02); prueba CP-15 sobre rutas con `..`. |
| RIES-07 | El estado en memoria genera confusión (el usuario cree que el CSV cambió) | Bajo | Media | Dejar explícito que el servidor es de solo lectura y no persiste (RNF-10, RNF-11). |
| RIES-08 | Cambia el protocolo MCP o el SDK y el servidor deja de conectar | Medio | Baja | Fijar versión del SDK; CU-01-E2 contempla incompatibilidad de versión. |

---

## 1.11 Decisiones pendientes

| ID | Decisión | Opciones | Impacto |
|----|----------|----------|---------|
| D-01 | Política de error de `cargar_tareas` | `estricto` (rechaza todo) vs. `tolerante` (descarta fila y advierte) | Contrato H-01, UX, RIES-02 |
| D-02 | Filas duplicadas | Conservar primera / conservar última / rechazar | Conteos del informe |
| D-03 | Columnas extra | Ignorar con advertencia / rechazar archivo | Compatibilidad con CSVs reales |
| D-04 | Coincidencia de responsable | Exacta sensible a mayúsculas / normalizada | RF-04, RIES-03 |
| D-05 | "Próximas entregas" con tarea completada | Listarla / excluirla | RF-06 |
| D-06 | Horizonte por defecto de "próximas entregas" | 7 días / 14 días / otro | RF-06, demo |
| D-07 | Orden de la lista de vencidas | Por fecha / por prioridad / sin orden | UX del informe |
| D-08 | Modelo de sesión | Colección única reemplazada / varias colecciones | Modelo de clases, RIES-07 |

---

## 1.12 Pendientes del documento de alcance

- **[DEFINIR] S-01 / S-02 / S-04:** confirmar el formato exacto del CSV (columnas, orden, separador, formato de fecha).
- **[DEFINIR] S-06 / S-07:** confirmar las listas cerradas de estados y prioridades.
- **[DEFINIR] S-10 / R-03:** definir el límite de tamaño de archivo y la lista de dependencias permitidas.
- **[DEFINIR] B-04:** decidir si "hoy" debe ser la fecha real del sistema o un parámetro inyectable (afecta CE-04 y las pruebas con fechas límite iguales a hoy).
- **[DEFINIR] B-05 / D-01:** definir la política de tolerancia ante filas inválidas (estricto vs. tolerante).
- Resolver **D-01 a D-08** antes de implementar H-01 (afectan contrato y comportamientos).
- Confirmar si RNF-02 debe garantizarse también ante rutas relativas con `..` (directorio superior).
- Confirmar si debe existir un requisito de auditoría (qué archivo se cargó, cuándo). No está contemplado en la V1.
- Confirmar si el servidor debe mantener el CSV cargado entre llamadas (modelo sesionado) o recargarlo en cada consulta (modelo sin estado). Ver `flujo_de_datos.md`.
