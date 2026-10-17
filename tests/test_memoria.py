"""Prueba de memoria — RNF-07.

El servidor debe operar con un consumo de memoria acotado: sin crecimiento
sostenido entre llamadas consecutivas. Se verifica con ``tracemalloc``
(biblioteca estándar), sin dependencias externas.
"""

from __future__ import annotations

import gc
import tempfile
import tracemalloc
import unittest
from datetime import date
from pathlib import Path

from taskreporter.carga import cargar_tareas
from taskreporter.informes import (
    detectar_vencidas,
    informe_completo,
    informe_por_responsable,
    proximas_entregas,
)
from taskreporter.modelos import Tarea

TAREAS_PRUEBA = 1_000
LLAMADAS = 50
#: Crecimiento máximo admitido entre la medición de referencia y la final.
#: Sin una fuga real, las llamadas no acumulan memoria: el crecimiento
#: medido es del orden de unos pocos KB.
UMBRAL_CRECIMIENTO = 1024 * 1024  # 1 MB

ESTADOS = ("pendiente", "en_curso", "completada")
PRIORIDADES = ("alta", "media", "baja")


def generar_tareas(cantidad: int):
    return [
        Tarea(
            titulo=f"Tarea {i}",
            responsable=f"Responsable {i % 20}",
            estado=ESTADOS[i % 3],
            fecha_limite=date(2026, (i % 12) + 1, (i % 28) + 1),
            prioridad=PRIORIDADES[i % 3],
        )
        for i in range(cantidad)
    ]


def memoria_actual() -> int:
    gc.collect()
    return tracemalloc.get_traced_memory()[0]


class PruebasMemoria(unittest.TestCase):
    """RNF-07: sin crecimiento sostenido entre llamadas consecutivas."""

    @classmethod
    def setUpClass(cls):
        tracemalloc.start()

    @classmethod
    def tearDownClass(cls):
        tracemalloc.stop()

    def test_rnf07_informes_consecutivos_sin_fuga(self):
        tareas = generar_tareas(TAREAS_PRUEBA)
        hoy = date.today()

        # Calentamiento: las primeras llamadas crean cachés y estructuras.
        for _ in range(5):
            informe_completo(tareas, hoy)

        base = memoria_actual()
        for _ in range(LLAMADAS):
            informe_completo(tareas, hoy)
            detectar_vencidas(tareas, hoy)
            informe_por_responsable(tareas, "Responsable 3", hoy)
            proximas_entregas(tareas, hoy)
        crecimiento = memoria_actual() - base

        self.assertLess(
            crecimiento,
            UMBRAL_CRECIMIENTO,
            f"{LLAMADAS * 4} llamadas consecutivas acumularon "
            f"{crecimiento / 1024:.0f} KB (umbral {UMBRAL_CRECIMIENTO / 1024:.0f} KB).",
        )

    def test_rnf07_recargas_sucesivas_sin_acumulacion(self):
        """DEC-22: cada carga reemplaza la colección; no debe acumular memoria."""
        archivo = tempfile.NamedTemporaryFile(
            "w", suffix=".csv", delete=False, encoding="utf-8"
        )
        archivo.write("titulo,responsable,estado,fecha_limite,prioridad\n")
        for i in range(TAREAS_PRUEBA):
            archivo.write(
                f"Tarea {i},Responsable {i % 20},pendiente,2026-06-15,media\n"
            )
        archivo.close()

        try:
            # Calentamiento y referencia.
            for _ in range(3):
                cargar_tareas(archivo.name)
                informe_completo(cargar_tareas(archivo.name).tareas, date.today())

            base = memoria_actual()
            for _ in range(20):
                resultado = cargar_tareas(archivo.name)
                informe_completo(resultado.tareas, date.today())
            crecimiento = memoria_actual() - base

            self.assertLess(
                crecimiento,
                UMBRAL_CRECIMIENTO,
                f"20 recargas acumularon {crecimiento / 1024:.0f} KB "
                "(las recargas deben reemplazar, no acumular — DEC-22).",
            )
        finally:
            Path(archivo.name).unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
