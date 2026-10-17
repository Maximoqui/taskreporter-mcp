"""Pruebas de integración del servidor MCP (RF-01, CU-01 a CU-06).

Verifican que las 6 herramientas quedan expuestas y que el flujo
completo — cargar → informar — funciona sobre la colección de sesión.
"""

from __future__ import annotations

import asyncio
import tempfile
import unittest
from pathlib import Path

from taskreporter import servidor as s

ENCABEZADO = "titulo,responsable,estado,fecha_limite,prioridad"

CSV_PRUEBA = (
    ENCABEZADO + "\n"
    "Diseño API,MARÍA,pendiente,2020-01-01,alta\n"
    "Escribir tests,maría,completada,2026-01-01,media\n"
    "Revisar PR,Juan,en_curso,2099-01-01,baja\n"
)


def escribir_csv(texto: str) -> str:
    archivo = tempfile.NamedTemporaryFile(
        "w", suffix=".csv", delete=False, encoding="utf-8"
    )
    archivo.write(texto)
    archivo.close()
    return archivo.name


class PruebasExposicion(unittest.TestCase):
    """RF-01: el servidor expone exactamente las 6 herramientas."""

    def test_rf01_seis_herramientas_expuestas(self):
        herramientas = asyncio.run(s.mcp.list_tools())
        nombres = sorted(h.name for h in herramientas)
        self.assertEqual(
            nombres,
            [
                "cargar_tareas",
                "detectar_vencidas",
                "informe_completo",
                "informe_por_responsable",
                "informe_rango_fechas",
                "proximas_entregas",
            ],
        )


class PruebasFlujoCompleto(unittest.TestCase):
    """CU-04 a CU-06: flujo cargar → informar → vencidas."""

    def setUp(self):
        s._coleccion.clear()
        self.ruta = escribir_csv(CSV_PRUEBA)

    def tearDown(self):
        s._coleccion.clear()
        Path(self.ruta).unlink(missing_ok=True)

    def test_cargar_deja_la_coleccion_en_sesion(self):
        resultado = s.cargar_tareas_herramienta(self.ruta)
        self.assertEqual(resultado["total_cargadas"], 3)
        self.assertEqual(len(s._coleccion), 3)

    def test_cargar_sin_datos_previos_informe_completo(self):
        """RF-16: informar antes de cargar responde sin_datos."""
        resultado = s.informe_completo_herramienta()
        self.assertEqual(resultado["error"]["codigo"], "sin_datos")

    def test_cargar_inexistente_devuelve_error_estructurado(self):
        resultado = s.cargar_tareas_herramienta("/ruta/inexistente.csv")
        self.assertEqual(resultado["estado_carga"], "fallida")
        self.assertEqual(resultado["error"]["codigo"], "archivo_no_encontrado")

    def test_flujo_cargar_informe_vencidas(self):
        s.cargar_tareas_herramienta(self.ruta)

        informe = s.informe_completo_herramienta()
        self.assertEqual(informe["total_tareas"], 3)
        # Solo "Diseño API" está vencida; la completada no cuenta (RF-13).
        self.assertEqual(informe["seccion_vencidas"]["total"], 1)
        self.assertIn("seccion_por_estado", informe)
        self.assertIn("seccion_carga_por_responsable", informe)
        self.assertIn("seccion_proximas_entregas", informe)

        vencidas = s.detectar_vencidas_herramienta()
        self.assertEqual(vencidas["total_vencidas"], 1)
        self.assertEqual(vencidas["tareas"][0]["titulo"], "Diseño API")

    def test_informe_por_responsable_normalizado(self):
        """DEC-13: "MARÍA" y "maría" se agrupan bajo la misma clave."""
        s.cargar_tareas_herramienta(self.ruta)
        informe = s.informe_por_responsable_herramienta("MARÍA")
        self.assertEqual(informe["total_responsable"], 2)

    def test_rango_fechas_y_fecha_invalida(self):
        s.cargar_tareas_herramienta(self.ruta)
        informe = s.informe_rango_fechas_herramienta("2020-01-01", "2026-12-31")
        self.assertEqual(informe["total_en_rango"], 2)

        invalida = s.informe_rango_fechas_herramienta("ayer", "2026-12-31")
        self.assertEqual(invalida["error"]["codigo"], "fecha_invalida")

    def test_cargar_reemplaza_la_coleccion_anterior(self):
        """DEC-22: cada carga reemplaza la anterior; no hay histórico."""
        s.cargar_tareas_herramienta(self.ruta)
        otra = escribir_csv(ENCABEZADO + "\nÚnica,Ana,pendiente,2026-12-31,alta\n")
        try:
            s.cargar_tareas_herramienta(otra)
            self.assertEqual(len(s._coleccion), 1)
            self.assertEqual(s._coleccion[0].titulo, "Única")
        finally:
            Path(otra).unlink(missing_ok=True)

    def test_hoy_no_es_parametro_publico(self):
        """DEC-12: 'hoy' no se expone como parámetro de herramienta."""
        import inspect

        for funcion in (
            s.informe_completo_herramienta,
            s.detectar_vencidas_herramienta,
            s.proximas_entregas_herramienta,
        ):
            self.assertNotIn("hoy", inspect.signature(funcion).parameters)


if __name__ == "__main__":
    unittest.main()
