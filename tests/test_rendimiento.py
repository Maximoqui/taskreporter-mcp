"""Prueba de rendimiento — RNF-04 / DEC-25.

Umbral: 10.000 filas cargadas e informadas en menos de 2 segundos.
"""

from __future__ import annotations

import os
import tempfile
import time
import unittest
from datetime import date

from taskreporter.carga import cargar_tareas
from taskreporter.informes import informe_completo

UMBRAL_SEGUNDOS = 2.0  # DEC-25
TOTAL_FILAS = 10_000  # DEC-08 / DEC-25

ESTADOS = ("pendiente", "en_curso", "completada")
PRIORIDADES = ("alta", "media", "baja")


def generar_csv(cantidad: int) -> str:
    """CSV sintético válido de ``cantidad`` tareas (sin duplicados)."""
    lineas = ["titulo,responsable,estado,fecha_limite,prioridad"]
    for i in range(cantidad):
        estado = ESTADOS[i % 3]
        prioridad = PRIORIDADES[i % 3]
        mes = (i % 12) + 1
        dia = (i % 28) + 1
        lineas.append(
            f"Tarea {i},Responsable {i % 50},{estado},"
            f"2026-{mes:02d}-{dia:02d},{prioridad}"
        )
    with tempfile.NamedTemporaryFile(
        "w", suffix=".csv", delete=False, encoding="utf-8"
    ) as archivo:
        archivo.write("\n".join(lineas))
        return archivo.name


class PruebasRendimiento(unittest.TestCase):
    """RNF-04: la carga y el primer informe deben responder en < 2 s."""

    def test_rnf04_10000_filas_en_menos_de_2_segundos(self):
        ruta = generar_csv(TOTAL_FILAS)
        try:
            inicio = time.perf_counter()
            resultado = cargar_tareas(ruta)
            informe = informe_completo(resultado.tareas, date.today())
            transcurrido = time.perf_counter() - inicio
        finally:
            os.unlink(ruta)

        self.assertEqual(resultado.total_cargadas, TOTAL_FILAS)
        self.assertEqual(informe["total_tareas"], TOTAL_FILAS)
        self.assertLess(
            transcurrido,
            UMBRAL_SEGUNDOS,
            f"Carga + informe de {TOTAL_FILAS} filas tardó "
            f"{transcurrido:.2f}s; el umbral es {UMBRAL_SEGUNDOS}s (DEC-25).",
        )


if __name__ == "__main__":
    unittest.main()
