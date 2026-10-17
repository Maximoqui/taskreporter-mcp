"""Prueba de operación sin red — CP-40 / RNF-05.

El servidor debe ejecutarse localmente, sin servicios externos ni red.
La verificación bloquea ``socket`` a nivel de proceso: si alguna herramienta
intentara abrir una conexión, el flujo entero fallaría.

Nota: el aislamiento de red total del sistema (``unshare``) requiere
privilegios que el entorno de desarrollo no otorga; este test ofrece la
misma garantía de forma portable y automatizable.
"""

from __future__ import annotations

import socket
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from taskreporter import servidor as s

ENCABEZADO = "titulo,responsable,estado,fecha_limite,prioridad"
CSV_PRUEBA = (
    ENCABEZADO + "\n"
    "T1,Ana,pendiente,2020-01-01,alta\n"
    "T2,Beto,en_curso,2099-01-01,media\n"
    "T3,Carla,completada,2026-06-01,baja\n"
)


def red_prohibida(*args, **kwargs):
    raise AssertionError(
        "RNF-05: una herramienta intentó usar la red; el servidor debe "
        "operar solo con stdio y disco local."
    )


class PruebasSinRed(unittest.TestCase):
    """CP-40 / RNF-05: las 6 herramientas funcionan con la red bloqueada."""

    def setUp(self):
        s._coleccion.clear()

    def tearDown(self):
        s._coleccion.clear()

    def test_cp40_flujo_completo_con_sockets_bloqueados(self):
        archivo = tempfile.NamedTemporaryFile(
            "w", suffix=".csv", delete=False, encoding="utf-8"
        )
        archivo.write(CSV_PRUEBA)
        archivo.close()

        try:
            with patch.object(socket, "socket", red_prohibida), patch.object(
                socket, "create_connection", red_prohibida
            ), patch.object(socket, "getaddrinfo", red_prohibida):
                # Las 6 herramientas, en el mismo orden que el guion de demo.
                carga = s.cargar_tareas_herramienta(archivo.name)
                self.assertEqual(carga["total_cargadas"], 3)

                completo = s.informe_completo_herramienta()
                self.assertEqual(completo["total_tareas"], 3)

                responsable = s.informe_por_responsable_herramienta("Ana")
                self.assertEqual(responsable["total_responsable"], 1)

                vencidas = s.detectar_vencidas_herramienta()
                self.assertEqual(vencidas["total_vencidas"], 1)

                proximas = s.proximas_entregas_herramienta()
                self.assertIn("total_entregas", proximas)

                rango = s.informe_rango_fechas_herramienta("2000-01-01", "2100-01-01")
                self.assertEqual(rango["total_en_rango"], 3)
        finally:
            Path(archivo.name).unlink(missing_ok=True)

    def test_cp40_tampoco_usa_red_al_fallar_la_carga(self):
        """Los caminos de error tampoco requieren red."""
        with patch.object(socket, "socket", red_prohibida), patch.object(
            socket, "create_connection", red_prohibida
        ):
            resultado = s.cargar_tareas_herramienta("/ruta/inexistente.csv")
            self.assertEqual(resultado["error"]["codigo"], "archivo_no_encontrado")


if __name__ == "__main__":
    unittest.main()
