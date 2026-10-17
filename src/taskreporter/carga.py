"""Carga y validación del CSV de tareas — herramienta H-01.

Punto único de acceso al disco de todo el sistema (RNF-02, B-08). Ninguna
otra herramienta abre archivos: después de la carga, los informes trabajan
sobre la colección en memoria.

Decisiones aplicadas:

- DEC-01 columnas requeridas por nombre; el orden no importa.
- DEC-02 columnas extra se ignoran con advertencia.
- DEC-03 separador coma; DEC-04 UTF-8 con o sin BOM; DEC-05 fecha AAAA-MM-DD.
- DEC-06 / DEC-07 estados y prioridades válidos.
- DEC-08 límite de 5 MB y 10.000 filas.
- DEC-09 política tolerante por defecto, estricta opcional.
- DEC-10 duplicados: se conserva la primera aparición.
- DEC-23 se usa la ruta literal indicada por el usuario.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

from .modelos import (
    ESTADOS_VALIDOS,
    MAXIMO_BYTES,
    MAXIMO_FILAS,
    PRIORIDADES_VALIDAS,
    SEPARADOR_CSV,
    Tarea,
    normalizar_texto,
)

COLUMNAS_REQUERIDAS: tuple[str, ...] = (
    "titulo",
    "responsable",
    "estado",
    "fecha_limite",
    "prioridad",
)

POLITICA_TOLERANTE = "tolerante"
POLITICA_ESTRICTA = "estricto"


class ErrorCarga(Exception):
    """Error de carga con código de alto nivel y mensaje en español (RNF-09).

    El mensaje nunca incluye trazas ni detalles internos del sistema.
    """

    def __init__(self, codigo: str, mensaje: str) -> None:
        super().__init__(mensaje)
        self.codigo = codigo
        self.mensaje = mensaje

    def a_dict(self) -> dict[str, str]:
        return {"codigo": self.codigo, "mensaje": self.mensaje}


@dataclass(slots=True)
class ResultadoCarga:
    """Salida de H-01 según el contrato."""

    estado_carga: str
    total_leidas: int = 0
    total_cargadas: int = 0
    total_descartadas: int = 0
    advertencias: list[str] = field(default_factory=list)
    tareas: list[Tarea] = field(default_factory=list)

    def a_dict(self, incluir_tareas: bool = False) -> dict[str, object]:
        """Estructura de respuesta (RNF-12). Las tareas se quedan en sesión."""
        salida: dict[str, object] = {
            "estado_carga": self.estado_carga,
            "total_leidas": self.total_leidas,
            "total_cargadas": self.total_cargadas,
            "total_descartadas": self.total_descartadas,
            "advertencias": list(self.advertencias),
        }
        if incluir_tareas:
            salida["tareas"] = [t.a_dict() for t in self.tareas]
        return salida


def _leer_texto(ruta: Path) -> str:
    """Abre y lee el archivo, traduciendo cada fallo a un código (CU-10)."""
    if not ruta.exists():
        raise ErrorCarga(
            "archivo_no_encontrado",
            f"No existe ningún archivo en la ruta indicada: {ruta}",
        )
    if ruta.is_dir():
        raise ErrorCarga(
            "no_es_archivo",
            f"La ruta indicada es un directorio, no un archivo: {ruta}",
        )
    if ruta.stat().st_size > MAXIMO_BYTES:
        raise ErrorCarga(
            "archivo_demasiado_grande",
            f"El archivo supera el máximo permitido de {MAXIMO_BYTES // (1024 * 1024)} MB.",
        )
    try:
        # utf-8-sig absorve el BOM si lo hay (DEC-04).
        return ruta.read_text(encoding="utf-8-sig")
    except PermissionError as exc:
        raise ErrorCarga(
            "acceso_denegado",
            "No se tiene permiso de lectura sobre el archivo indicado.",
        ) from exc
    except UnicodeDecodeError as exc:
        raise ErrorCarga(
            "codificacion_invalida",
            "El archivo no está en codificación UTF-8, que es la admitida.",
        ) from exc
    except OSError as exc:
        raise ErrorCarga(
            "acceso_denegado",
            "No se pudo leer el archivo indicado.",
        ) from exc


def _parsear_fecha(valor: str) -> date | None:
    """Accepta solo ``AAAA-MM-DD`` (DEC-05). Devuelve ``None`` si no parsea."""
    texto = valor.strip()
    try:
        return datetime.strptime(texto, "%Y-%m-%d").date()
    except ValueError:
        return None


def _validar_encabezado(campos: list[str]) -> None:
    """Exige las 5 columnas por nombre; el orden no importa (DEC-01, RF-08)."""
    presentes = {normalizar_texto(c) for c in campos}
    faltantes = [c for c in COLUMNAS_REQUERIDAS if normalizar_texto(c) not in presentes]
    if faltantes:
        raise ErrorCarga(
            "columnas_faltantes",
            f"Faltan las columnas requeridas: {', '.join(faltantes)}.",
        )


def _fila_a_tarea(fila: dict[str, str], numero: int) -> Tarea:
    """Convierte una fila ya con las columnas presentes en una :class:`Tarea`.

    Lanza :class:`ValueError` con mensaje en español si algún valor no es
    válido; quien llama decide si lo descarta (tolerante) o aborta (estricto).
    """
    titulo = (fila.get("titulo") or "").strip()
    if not titulo:
        raise ValueError(f"fila {numero}: el título está vacío")

    estado = normalizar_texto(fila.get("estado") or "")
    if estado not in ESTADOS_VALIDOS:
        leido = (fila.get("estado") or "").strip() or "(vacío)"
        raise ValueError(
            f"fila {numero}: estado no válido '{leido}'. "
            f"Se admiten: {', '.join(sorted(ESTADOS_VALIDOS))}"
        )

    prioridad = normalizar_texto(fila.get("prioridad") or "")
    if prioridad not in PRIORIDADES_VALIDAS:
        leido = (fila.get("prioridad") or "").strip() or "(vacío)"
        raise ValueError(
            f"fila {numero}: prioridad no válida '{leido}'. "
            f"Se admiten: {', '.join(sorted(PRIORIDADES_VALIDAS))}"
        )

    fecha = _parsear_fecha(fila.get("fecha_limite") or "")
    if fecha is None:
        leido = (fila.get("fecha_limite") or "").strip() or "(vacío)"
        raise ValueError(
            f"fila {numero}: fecha límite '{leido}' no tiene el formato AAAA-MM-DD"
        )

    # DEC-11: responsable vacío se admite y se agrupa como "(sin responsable)".
    responsable = (fila.get("responsable") or "").strip() or "(sin responsable)"

    return Tarea(
        titulo=titulo,
        responsable=responsable,
        estado=estado,
        fecha_limite=fecha,
        prioridad=prioridad,
    )


def cargar_tareas(
    ruta_archivo: str, politica_error: str = POLITICA_TOLERANTE
) -> ResultadoCarga:
    """H-01: lee y valida el CSV, devolviendo la colección para la sesión.

    :raises ErrorCarga: ante un problema que impide cargar (archivo
        inexistente, formato inválido en modo estricto, etc.).
    """
    if politica_error not in (POLITICA_TOLERANTE, POLITICA_ESTRICTA):
        raise ErrorCarga(
            "parametro_invalido",
            f"Política de error no válida '{politica_error}'. "
            f"Se admiten: {POLITICA_TOLERANTE}, {POLITICA_ESTRICTA}.",
        )

    # DEC-23: se usa literalmente la ruta que indicó el usuario.
    ruta = Path(ruta_archivo).expanduser()
    texto = _leer_texto(ruta)

    # BOM inicial residual, por si utf-8-sig no lo absorbió (DEC-04).
    if texto.startswith("﻿"):
        texto = texto.lstrip("﻿")

    lector = csv.reader(texto.splitlines(), delimiter=SEPARADOR_CSV)
    try:
        encabezado = next(lector)
    except StopIteration:
        raise ErrorCarga(
            "columnas_faltantes",
            "El archivo está vacío: no contiene encabezado.",
        ) from None

    _validar_encabezado(encabezado)

    indice = {normalizar_texto(nombre): i for i, nombre in enumerate(encabezado)}
    requeridas_norm = {normalizar_texto(c) for c in COLUMNAS_REQUERIDAS}
    # DEC-02: las columnas del encabezado que no son requeridas se ignoran.
    columnas_extra = [c for c in encabezado if normalizar_texto(c) not in requeridas_norm]

    advertencias: list[str] = []
    if columnas_extra:
        advertencias.append(
            f"Se ignoraron {len(columnas_extra)} columna(s) no requerida(s): "
            f"{', '.join(c for c in columnas_extra if c.strip())}."
        )

    def fila_como_dict(brutas: list[str]) -> dict[str, str]:
        salida: dict[str, str] = {}
        for nombre in COLUMNAS_REQUERIDAS:
            pos = indice.get(normalizar_texto(nombre))
            salida[nombre] = brutas[pos].strip() if pos is not None and pos < len(brutas) else ""
        return salida

    tareas: list[Tarea] = []
    vistas: set[tuple[str, str]] = set()
    descartadas = 0
    duplicadas = 0
    errores: list[str] = []
    total_leidas = 0

    for numero, brutas in enumerate(lector, start=2):
        if not any(c.strip() for c in brutas):
            continue  # fila en blanco
        total_leidas += 1

        if total_leidas > MAXIMO_FILAS:
            raise ErrorCarga(
                "archivo_demasiado_grande",
                f"El archivo supera el máximo de {MAXIMO_FILAS} filas.",
            )

        fila = fila_como_dict(brutas)
        try:
            tarea = _fila_a_tarea(fila, numero)
        except ValueError as exc:
            if politica_error == POLITICA_ESTRICTA:
                # DEC-09: en modo estricto se rechaza todo el archivo.
                raise ErrorCarga("filas_invalidas", str(exc)) from None
            errores.append(str(exc))
            descartadas += 1
            continue

        # DEC-10: duplicado por (título, responsable) → se conserva la primera.
        clave = (normalizar_texto(tarea.titulo), normalizar_responsable_clave(tarea))
        if clave in vistas:
            duplicadas += 1
            descartadas += 1
            continue
        vistas.add(clave)
        tareas.append(tarea)

    if errores:
        advertencias.append(
            f"{len(errores)} fila(s) descartada(s) por valores no válidos: "
            + "; ".join(errores)
        )
    if duplicadas:
        # DEC-10: se informa la cantidad de duplicadas descartadas.
        advertencias.append(
            f"{duplicadas} fila(s) duplicada(s) descartada(s); se conservó la primera aparición."
        )
    if total_leidas == 0:
        # CU-03-E1: no es error, es una carga exitosa con advertencia.
        advertencias.append("El archivo no contiene tareas.")

    estado = "exitosa_con_advertencias" if advertencias else "exitosa"
    return ResultadoCarga(
        estado_carga=estado,
        total_leidas=total_leidas,
        total_cargadas=len(tareas),
        total_descartadas=descartadas,
        advertencias=advertencias,
        tareas=tareas,
    )


def normalizar_responsable_clave(tarea: Tarea) -> str:
    """Clave de duplicado con la responsabilidad normalizada (DEC-13)."""
    return normalizar_texto(tarea.responsable)
