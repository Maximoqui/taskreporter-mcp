"""Servidor MCP de TaskReporter — expone las 6 herramientas al agente de IA.

Es la capa más externa: valida la entrada, orquesta ``carga`` / ``informes`` y
devuelve resultados estructurados (RNF-12). No contiene lógica de cálculo ni
accede al disco por su cuenta (RNF-02).

Decisiones aplicadas en esta capa:

- DEC-12 la fecha "hoy" se resuelve aquí con la fecha real del sistema y se
  pasa como parámetro interno; no se expone como parámetro de herramienta.
- DEC-09 la política de error por defecto de ``cargar_tareas`` es tolerante.
- DEC-15 horizonte por defecto de 7 días en ``proximas_entregas``.
"""

from __future__ import annotations

from datetime import date

from mcp.server.mcpserver import MCPServer

from . import __version__
from .carga import ErrorCarga, cargar_tareas
from .informes import (
    HORIZONTE_POR_DEFECTO,
    ErrorInformes,
    detectar_vencidas as _detectar_vencidas,
    informe_completo as _informe_completo,
    informe_por_responsable as _informe_por_responsable,
    informe_rango_fechas as _informe_rango_fechas,
    parsear_fecha,
    proximas_entregas as _proximas_entregas,
)
from .modelos import Tarea

mcp = MCPServer(
    name="taskreporter-mcp",
    version=__version__,
    instructions=(
        "Servidor de informes de tareas. Use cargar_tareas para leer un CSV y "
        "luego las herramientas de informe para responder preguntas sobre "
        "estados, vencidas, carga por responsable y próximas entregas."
    ),
)

#: Colección en memoria de la sesión (B-02, DEC-22: colección única).
_coleccion: list[Tarea] = []


def _hoy() -> date:
    """Fecha de referencia del sistema (DEC-12)."""
    return date.today()


def _resultado(carga_result: object) -> dict[str, object]:
    return carga_result.a_dict()  # type: ignore[attr-defined]


@mcp.tool(
    name="cargar_tareas",
    description=(
        "H-01. Lee y valida un CSV de tareas desde una ruta local y lo deja "
        "cargado en la sesión. Requiere las columnas titulo, responsable, "
        "estado, fecha_limite (AAAA-MM-DD) y prioridad. Devuelve totales y "
        "advertencias. Reemplaza la colección cargada anteriormente."
    ),
)
def cargar_tareas_herramienta(
    ruta_archivo: str, politica_error: str = "tolerante"
) -> dict[str, object]:
    """Carga el CSV y lo deja como colección activa de la sesión (DEC-22)."""
    global _coleccion
    try:
        resultado = cargar_tareas(ruta_archivo, politica_error)
    except ErrorCarga as exc:
        # El error sale estructurado y en español, sin trazas (RNF-09).
        return {"estado_carga": "fallida", "error": exc.a_dict()}
    # DEC-22: cada carga reemplaza la anterior; no hay histórico.
    _coleccion = resultado.tareas
    return resultado.a_dict()


@mcp.tool(
    name="informe_completo",
    description=(
        "H-02. Genera el informe con las 4 métricas sobre todas las tareas "
        "cargadas: tareas por estado, vencidas, carga por responsable y "
        "próximas entregas."
    ),
)
def informe_completo_herramienta() -> dict[str, object]:
    try:
        return _informe_completo(_coleccion, _hoy())
    except ErrorInformes as exc:
        return {"error": exc.a_dict()}


@mcp.tool(
    name="informe_por_responsable",
    description=(
        "H-03. Genera el informe filtrado por un responsable. La "
        "coincidencia del nombre no distingue mayúsculas ni acentos."
    ),
)
def informe_por_responsable_herramienta(responsable: str) -> dict[str, object]:
    try:
        return _informe_por_responsable(_coleccion, responsable, _hoy())
    except ErrorInformes as exc:
        return {"error": exc.a_dict()}


@mcp.tool(
    name="detectar_vencidas",
    description=(
        "H-04. Lista las tareas vencidas: no completadas cuya fecha límite es "
        "anterior a hoy, ordenadas por fecha (la más vencida primero)."
    ),
)
def detectar_vencidas_herramienta() -> dict[str, object]:
    try:
        return _detectar_vencidas(_coleccion, _hoy())
    except ErrorInformes as exc:
        return {"error": exc.a_dict()}


@mcp.tool(
    name="proximas_entregas",
    description=(
        "H-05. Lista las tareas con fecha límite dentro de un horizonte de "
        "días (por defecto 7), incluyendo hoy y excluyendo las completadas."
    ),
)
def proximas_entregas_herramienta(horizonte_dias: int = HORIZONTE_POR_DEFECTO) -> dict[str, object]:
    try:
        return _proximas_entregas(_coleccion, _hoy(), horizonte_dias)
    except ErrorInformes as exc:
        return {"error": exc.a_dict()}


@mcp.tool(
    name="informe_rango_fechas",
    description=(
        "H-06. Genera el informe acotado a las tareas cuya fecha límite cae "
        "entre fecha_inicio y fecha_fin (ambas en AAAA-MM-DD, extremos "
        "incluidos)."
    ),
)
def informe_rango_fechas_herramienta(fecha_inicio: str, fecha_fin: str) -> dict[str, object]:
    try:
        inicio = parsear_fecha(fecha_inicio, "fecha_inicio")
        fin = parsear_fecha(fecha_fin, "fecha_fin")
        return _informe_rango_fechas(_coleccion, inicio, fin, _hoy())
    except ErrorInformes as exc:
        return {"error": exc.a_dict()}


def main() -> None:
    """Punto de entrada: servidor MCP por stdio (CU-01)."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
