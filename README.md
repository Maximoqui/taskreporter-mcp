# taskreporter-mcp

Servidor MCP que expone herramientas para leer un CSV de tareas y generar informes con métricas (estados, vencidas, carga por responsable, próximas entregas) para agentes de IA.

El agente de IA interpreta la pregunta del usuario en lenguaje natural, llama a la herramienta MCP correspondiente y devuelve el resultado calculado: *"¿cuántas tareas vencidas tenemos?"*, *"¿cuál es la carga de María?"*, *"¿qué se entrega esta semana?"*.

## Herramientas

| Herramienta | Propósito |
|-------------|-----------|
| `cargar_tareas` | Lee y valida un CSV desde una ruta local; lo deja cargado en la sesión |
| `informe_completo` | Las 4 métricas sobre toda la colección |
| `informe_por_responsable` | Informe filtrado por responsable (sin distinguir mayúsculas ni acentos) |
| `detectar_vencidas` | Tareas no completadas con fecha límite anterior a hoy |
| `proximas_entregas` | Entregas dentro de un horizonte de días (por defecto 7) |
| `informe_rango_fechas` | Informe acotado a un rango de fechas (extremos incluidos) |

Todas las respuestas incluyen `fecha_referencia` con la fecha usada como "hoy".

## Formato del CSV

Separador coma, codificación UTF-8 (con o sin BOM), fechas `AAAA-MM-DD`. Se exigen las 5 columnas **por nombre** (el orden no importa); las columnas extra se ignoran con advertencia.

```csv
titulo,responsable,estado,fecha_limite,prioridad
Diseño del esquema de CSV,María,completada,2026-10-05,alta
```

- **Estados:** `pendiente`, `en_curso`, `completada`
- **Prioridades:** `alta`, `media`, `baja`
- Responsable vacío → se agrupa como `(sin responsable)`
- Límites: 5 MB y 10.000 filas

Un ejemplo completo está en [`datos/tareas_ejemplo.csv`](datos/tareas_ejemplo.csv).

## Requisitos

- Python 3.10 o superior
- SDK oficial de MCP (`mcp`), única dependencia de ejecución

## Instalación

```bash
python3 -m venv .venv
.venv/bin/pip install -e .
```

## Uso desde un cliente MCP

```json
{
  "mcpServers": {
    "taskreporter": {
      "command": "/ruta/a/.venv/bin/python",
      "args": ["-m", "taskreporter.servidor"]
    }
  }
}
```

El servidor usa transporte **stdio**. Pregunta de prueba: *"carga datos/tareas_ejemplo.csv y dime cuántas tareas vencidas tenemos"*.

## Proyecto

```
src/taskreporter/
  modelos.py    # entidad Tarea, estados/prioridades, normalización
  carga.py      # H-01: lectura y validación del CSV (único acceso a disco)
  informes.py   # H-02 a H-06: cálculo de métricas (puro, sin disco)
  servidor.py   # capa MCP: expone las 6 herramientas
tests/          # 58 pruebas (unittest, sin dependencias extra)
demo/           # demo de 3 minutos ejecutable con cliente MCP real
docs/           # alcance, casos de uso, flujo de datos, contrato, decisiones
datos/          # CSV de ejemplo
```

## Pruebas

```bash
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests
```

## Demo de 3 minutos

La demo del guion (`docs/casos_de_uso.md`) es un script ejecutable que usa el cliente oficial de MCP contra el servidor en proceso real:

```bash
.venv/bin/python demo/demo.py                # con pausas de narración (~3 min)
.venv/bin/python demo/demo.py --sin-pausas   # verificación automática
```

## Documentación

La especificación completa vive en [`docs/`](docs/):

- [`alcance.md`](docs/alcance.md) — objetivo, requisitos, restricciones, criterios de éxito
- [`casos_de_uso.md`](docs/casos_de_uso.md) — casos de uso, plan de pruebas y demo
- [`flujo_de_datos.md`](docs/flujo_de_datos.md) — diagrama de flujo y modelo de entidades
- [`contrato_herramientas.md`](docs/contrato_herramientas.md) — contrato de las 6 herramientas y trazabilidad
- [`decisiones.md`](docs/decisiones.md) — decisiones DEC-01 a DEC-26 (fuente única de verdad)

## Licencia

MIT
