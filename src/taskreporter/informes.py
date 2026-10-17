"""Cálculo de métricas e informes — herramientas H-02 a H-06.

Capa de cálculo: no accede al disco ni valida filas (separación de
responsabilidades de ``docs/flujo_de_datos.md``, §B-3). Opera siempre sobre
la colección ya cargada en la sesión; si está vacía, el error es ``sin_datos``.

Decisiones aplicadas:

- DEC-12 la fecha "hoy" entra como parámetro interno; no es público.
- DEC-14 las tareas completadas se excluyen de "próximas entregas".
- DEC-15 horizonte por defecto de 7 días.
- DEC-16 vencidas ordenadas por ``fecha_limite`` ascendente.
- DEC-17 ``informe_por_responsable`` no incluye carga por responsable.
- DEC-18 H-02 a H-06 devuelven siempre ``fecha_referencia``.
"""

from __future__ import annotations

from collections import Counter
from datetime import date, timedelta

from .modelos import Tarea, normalizar_responsable

HORIZONTE_POR_DEFECTO = 7  # DEC-15

SIN_DATOS = "sin_datos"


class ErrorInformes(Exception):
    """Error de una herramienta de informe con código de alto nivel (RNF-09)."""

    def __init__(self, codigo: str, mensaje: str) -> None:
        super().__init__(mensaje)
        self.codigo = codigo
        self.mensaje = mensaje

    def a_dict(self) -> dict[str, str]:
        return {"codigo": self.codigo, "mensaje": self.mensaje}


def exigir_datos(tareas: list[Tarea]) -> None:
    """RF-16: sin colección cargada, toda herramienta de informe responde ``sin_datos``."""
    if not tareas:
        raise ErrorInformes(
            SIN_DATOS,
            "No hay tareas cargadas. Ejecute primero cargar_tareas.",
        )


# ---------------------------------------------------------------------------
# Métricas base (reutilizadas por todas las herramientas)
# ---------------------------------------------------------------------------


def contar_por_estado(tareas: list[Tarea]) -> dict[str, int]:
    """RF-10: conteo de tareas por valor de la columna ``estado``."""
    conteo = Counter(t.estado for t in tareas)
    # Se devuelven siempre los estados válidos, aunque tengan 0.
    return {estado: conteo.get(estado, 0) for estado in ("pendiente", "en_curso", "completada")}


def listar_vencidas(tareas: list[Tarea], hoy: date) -> list[Tarea]:
    """RF-05 / RF-13 / RF-14 / DEC-16.

    Vencida = no completada y ``fecha_limite`` < hoy. Orden ascendente por
    fecha (la más vencida primero).
    """
    vencidas = [t for t in tareas if t.esta_vencida(hoy)]
    return sorted(vencidas, key=lambda t: (t.fecha_limite, t.titulo))


def contar_por_responsable(tareas: list[Tarea]) -> dict[str, int]:
    """RF-11: carga agrupada por responsable, con la etiqueta original.

    Dos responsables que solo difieren en mayúsculas o acentos se agrupan
    bajo una misma clave (DEC-13), mostrando la forma encontrada primero.
    """
    grupos: dict[str, list[Tarea]] = {}
    etiqueta: dict[str, str] = {}
    for t in tareas:
        clave = normalizar_responsable(t.responsable)
        grupos.setdefault(clave, []).append(t)
        etiqueta.setdefault(clave, t.responsable)
    return {etiqueta[k]: len(v) for k, v in sorted(grupos.items(), key=lambda kv: etiqueta[kv[0]])}


def listar_proximas_entregas(
    tareas: list[Tarea], hoy: date, horizonte_dias: int
) -> list[Tarea]:
    """RF-06 / DEC-14: entregas en ``[hoy, hoy+N]``, ambos extremos inclusive.

    Las tareas completadas quedan excluidas: una entrega ya hecha no es una
    "próxima entrega".
    """
    fin = hoy + timedelta(days=horizonte_dias)
    dentro = [t for t in tareas if not t.esta_completada and hoy <= t.fecha_limite <= fin]
    return sorted(dentro, key=lambda t: (t.fecha_limite, t.titulo))


def _datos_tarea(tarea: Tarea) -> dict[str, str]:
    return tarea.a_dict()


# ---------------------------------------------------------------------------
# Herramientas de informe
# ---------------------------------------------------------------------------


def informe_completo(tareas: list[Tarea], hoy: date) -> dict[str, object]:
    """H-02: las 4 métricas sobre toda la colección."""
    exigir_datos(tareas)
    vencidas = listar_vencidas(tareas, hoy)
    proximas = listar_proximas_entregas(tareas, hoy, HORIZONTE_POR_DEFECTO)
    return {
        "total_tareas": len(tareas),
        "fecha_referencia": hoy.isoformat(),  # DEC-18
        "seccion_por_estado": contar_por_estado(tareas),
        "seccion_vencidas": {
            "total": len(vencidas),
            "tareas": [_datos_tarea(t) for t in vencidas],
        },
        "seccion_carga_por_responsable": contar_por_responsable(tareas),
        "seccion_proximas_entregas": {
            "total": len(proximas),
            "horizonte_dias": HORIZONTE_POR_DEFECTO,  # DEC-15
            "tareas": [_datos_tarea(t) for t in proximas],
        },
    }


def informe_por_responsable(
    tareas: list[Tarea], responsable: str, hoy: date
) -> dict[str, object]:
    """H-03: métricas acotadas a un responsable (RF-04, RF-15, DEC-13, DEC-17)."""
    exigir_datos(tareas)
    if not responsable or not responsable.strip():
        raise ErrorInformes("responsable_vacio", "Debe indicar un responsable para filtrar.")

    subconjunto = [t for t in tareas if t.es_de(responsable)]
    vencidas = listar_vencidas(subconjunto, hoy)
    proximas = listar_proximas_entregas(subconjunto, hoy, HORIZONTE_POR_DEFECTO)
    # RF-15: un responsable sin tareas no es error; se devuelve un informe en 0.
    return {
        "responsable": responsable,
        "total_responsable": len(subconjunto),
        "fecha_referencia": hoy.isoformat(),
        "seccion_por_estado": contar_por_estado(subconjunto),
        "seccion_vencidas": {
            "total": len(vencidas),
            "tareas": [_datos_tarea(t) for t in vencidas],
        },
        "seccion_proximas_entregas": {
            "total": len(proximas),
            "horizonte_dias": HORIZONTE_POR_DEFECTO,
            "tareas": [_datos_tarea(t) for t in proximas],
        },
    }


def detectar_vencidas(tareas: list[Tarea], hoy: date) -> dict[str, object]:
    """H-04: lista de vencidas ordenada por fecha (RF-05, DEC-16)."""
    exigir_datos(tareas)
    vencidas = listar_vencidas(tareas, hoy)
    return {
        "total_vencidas": len(vencidas),
        "fecha_referencia": hoy.isoformat(),
        "tareas": [_datos_tarea(t) for t in vencidas],
    }


def proximas_entregas(
    tareas: list[Tarea], hoy: date, horizonte_dias: int = HORIZONTE_POR_DEFECTO
) -> dict[str, object]:
    """H-05: entregas dentro del horizonte (RF-06, DEC-14, DEC-15)."""
    exigir_datos(tareas)
    if horizonte_dias <= 0:
        raise ErrorInformes(
            "parametro_invalido",
            f"El horizonte debe ser un número entero positivo; se recibió {horizonte_dias}.",
        )
    entregas = listar_proximas_entregas(tareas, hoy, horizonte_dias)
    return {
        "horizonte_dias": horizonte_dias,
        "total_entregas": len(entregas),
        "fecha_referencia": hoy.isoformat(),
        "tareas": [_datos_tarea(t) for t in entregas],
    }


def informe_rango_fechas(
    tareas: list[Tarea],
    fecha_inicio: date,
    fecha_fin: date,
    hoy: date,
) -> dict[str, object]:
    """H-06: métricas acotadas a un rango de fechas, extremos inclusive (RF-07)."""
    exigir_datos(tareas)
    if fecha_inicio > fecha_fin:
        raise ErrorInformes(
            "rango_invalido",
            f"La fecha de inicio ({fecha_inicio.isoformat()}) es posterior a la de fin "
            f"({fecha_fin.isoformat()}).",
        )

    subconjunto = [
        t for t in tareas if fecha_inicio <= t.fecha_limite <= fecha_fin
    ]
    vencidas = listar_vencidas(subconjunto, hoy)
    return {
        "rango": {
            "fecha_inicio": fecha_inicio.isoformat(),
            "fecha_fin": fecha_fin.isoformat(),
        },
        "total_en_rango": len(subconjunto),
        "fecha_referencia": hoy.isoformat(),
        "seccion_por_estado": contar_por_estado(subconjunto),
        "seccion_vencidas": {
            "total": len(vencidas),
            "tareas": [_datos_tarea(t) for t in vencidas],
        },
        "seccion_carga_por_responsable": contar_por_responsable(subconjunto),
    }


def parsear_fecha(texto: str, campo: str = "fecha") -> date:
    """Convierte un texto ``AAAA-MM-DD``; si no parsea, error ``fecha_invalida`` (CU-08-E3)."""
    from datetime import datetime

    try:
        return datetime.strptime(texto.strip(), "%Y-%m-%d").date()
    except (ValueError, AttributeError):
        raise ErrorInformes(
            "fecha_invalida",
            f"El campo '{campo}' con valor '{texto}' no tiene el formato AAAA-MM-DD.",
        ) from None
