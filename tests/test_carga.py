"""Pruebas de carga y validación del CSV (H-01).

Equivalente a las pruebas CP-01 a CP-17 de ``docs/casos_de_uso.md``.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from taskreporter.carga import ErrorCarga, cargar_tareas

ENCABEZADO = "titulo,responsable,estado,fecha_limite,prioridad"


def escribir_csv(texto: str) -> str:
    """Escribe un CSV temporal y devuelve su ruta."""
    archivo = tempfile.NamedTemporaryFile(
        "w", suffix=".csv", delete=False, encoding="utf-8"
    )
    archivo.write(texto)
    archivo.close()
    return archivo.name


class PruebasCargaValida(unittest.TestCase):
    """CP-01, CP-02: carga de archivos válidos."""

    def test_cp01_csv_valido_carga_todo(self):
        ruta = escribir_csv(
            ENCABEZADO + "\n"
            "T1,Ana,pendiente,2026-11-01,alta\n"
            "T2,Beto,en_curso,2026-11-02,media\n"
            "T3,Carla,completada,2026-11-03,baja\n"
            "T4,Dani,pendiente,2026-11-04,alta\n"
            "T5,Eva,completada,2026-11-05,media\n"
        )
        resultado = cargar_tareas(ruta)
        self.assertEqual(resultado.total_cargadas, 5)
        self.assertEqual(resultado.total_descartadas, 0)
        self.assertEqual(resultado.estado_carga, "exitosa")

    def test_cp02_solo_encabezado_es_carga_vacia_no_error(self):
        """CU-03-E1: archivo sin filas no es un error."""
        ruta = escribir_csv(ENCABEZADO + "\n")
        resultado = cargar_tareas(ruta)
        self.assertEqual(resultado.estado_carga, "exitosa_con_advertencias")
        self.assertEqual(resultado.total_cargadas, 0)
        self.assertTrue(any("no contiene tareas" in a for a in resultado.advertencias))

    def test_cp11_columna_extra_se_ignora_con_advertencia(self):
        """DEC-02."""
        ruta = escribir_csv(
            "titulo,responsable,estado,fecha_limite,prioridad,nota\n"
            "T1,Ana,pendiente,2026-11-01,alta,algo\n"
        )
        resultado = cargar_tareas(ruta)
        self.assertEqual(resultado.total_cargadas, 1)
        self.assertTrue(any("columna" in a for a in resultado.advertencias))


class PruebasFormatoInvalido(unittest.TestCase):
    """CP-03 a CP-09: errores de formato (CU-09)."""

    def test_cp03_columna_faltante(self):
        """RF-08: el error nombra la columna ausente."""
        ruta = escribir_csv("titulo,estado\nT1,pendiente\n")
        with self.assertRaises(ErrorCarga) as ctx:
            cargar_tareas(ruta)
        self.assertEqual(ctx.exception.codigo, "columnas_faltantes")
        self.assertIn("fecha_limite", ctx.exception.mensaje)

    def test_cp04_varias_columnas_faltantes(self):
        ruta = escribir_csv("titulo\nT1\n")
        with self.assertRaises(ErrorCarga) as ctx:
            cargar_tareas(ruta)
        self.assertEqual(ctx.exception.codigo, "columnas_faltantes")
        for columna in ("responsable", "estado", "fecha_limite", "prioridad"):
            self.assertIn(columna, ctx.exception.mensaje)

    def test_cp05_estado_invalido_en_modo_estricto(self):
        ruta = escribir_csv(ENCABEZADO + "\nT1,Ana,hecha,2026-11-01,alta\n")
        with self.assertRaises(ErrorCarga) as ctx:
            cargar_tareas(ruta, politica_error="estricto")
        self.assertEqual(ctx.exception.codigo, "filas_invalidas")

    def test_cp06_estado_invalido_en_modo_tolerante(self):
        """DEC-09: tolerante descarta la fila y advierte, sin fallar."""
        ruta = escribir_csv(
            ENCABEZADO + "\n"
            "T1,Ana,hecha,2026-11-01,alta\n"
            "T2,Beto,pendiente,2026-11-01,alta\n"
        )
        resultado = cargar_tareas(ruta)
        self.assertEqual(resultado.total_cargadas, 1)
        self.assertEqual(resultado.total_descartadas, 1)
        self.assertTrue(any("no válido" in a for a in resultado.advertencias))

    def test_cp07_fecha_no_parseable(self):
        ruta = escribir_csv(ENCABEZADO + "\nT1,Ana,pendiente,mañana,alta\n")
        with self.assertRaises(ErrorCarga) as ctx:
            cargar_tareas(ruta, politica_error="estricto")
        self.assertEqual(ctx.exception.codigo, "filas_invalidas")

    def test_cp08_prioridad_invalida(self):
        ruta = escribir_csv(ENCABEZADO + "\nT1,Ana,pendiente,2026-11-01,critica\n")
        with self.assertRaises(ErrorCarga) as ctx:
            cargar_tareas(ruta, politica_error="estricto")
        self.assertEqual(ctx.exception.codigo, "filas_invalidas")

    def test_cp09_codificacion_no_utf8(self):
        archivo = tempfile.NamedTemporaryFile("wb", suffix=".csv", delete=False)
        archivo.write("titulo,responsable,estado,fecha_limite,prioridad\n".encode("latin-1"))
        # "Piñeda" en latin-1 (0xF1) no es UTF-8 válido (DEC-04).
        archivo.write("T1,Piñeda,pendiente,2026-11-01,alta\n".encode("latin-1"))
        archivo.close()
        with self.assertRaises(ErrorCarga) as ctx:
            cargar_tareas(archivo.name)
        self.assertEqual(ctx.exception.codigo, "codificacion_invalida")

    def test_cp10_duplicados_conserva_la_primera(self):
        """DEC-10."""
        ruta = escribir_csv(
            ENCABEZADO + "\n"
            "T1,Ana,pendiente,2026-11-01,alta\n"
            "T1,Ana,pendiente,2026-11-01,alta\n"
        )
        resultado = cargar_tareas(ruta)
        self.assertEqual(resultado.total_cargadas, 1)
        self.assertTrue(any("duplicada" in a for a in resultado.advertencias))


class PruebasAccesoDisco(unittest.TestCase):
    """CP-12 a CP-14, CP-16, CP-17: acceso al archivo y seguridad."""

    def test_cp12_archivo_inexistente(self):
        with self.assertRaises(ErrorCarga) as ctx:
            cargar_tareas("/ruta/que/no/existe.csv")
        self.assertEqual(ctx.exception.codigo, "archivo_no_encontrado")

    def test_cp13_ruta_es_directorio(self):
        with tempfile.TemporaryDirectory() as carpeta:
            with self.assertRaises(ErrorCarga) as ctx:
                cargar_tareas(carpeta)
        self.assertEqual(ctx.exception.codigo, "no_es_archivo")

    def test_cp14_archivo_sin_permiso(self):
        import os

        archivo = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False)
        archivo.write(ENCABEZADO + "\n")
        archivo.close()
        os.chmod(archivo.name, 0o000)
        try:
            if os.geteuid() == 0:
                self.skipTest("como root no se pueden simular permisos denegados")
            with self.assertRaises(ErrorCarga) as ctx:
                cargar_tareas(archivo.name)
            self.assertEqual(ctx.exception.codigo, "acceso_denegado")
        finally:
            os.chmod(archivo.name, 0o644)
            os.unlink(archivo.name)

    def test_cp17_error_sin_detalles_internos(self):
        """RNF-09: el mensaje no debe contener trazas."""
        with self.assertRaises(ErrorCarga) as ctx:
            cargar_tareas("/ruta/que/no/existe.csv")
        mensaje = str(ctx.exception)
        self.assertNotIn("Traceback", mensaje)
        self.assertNotIn("File \"", mensaje)


if __name__ == "__main__":
    unittest.main()
