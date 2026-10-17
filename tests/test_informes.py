"""Pruebas de cálculo de informes (H-02 a H-06).

Equivalente a las pruebas CP-18 a CP-38 de ``docs/casos_de_uso.md``.
Se usa ``unittest`` de la biblioteca estándar para no añadir dependencias
(DEC-24).
"""

from __future__ import annotations

import unittest
from datetime import date

from taskreporter.informes import (
    ErrorInformes,
    detectar_vencidas,
    contar_por_estado,
    contar_por_responsable,
    informe_completo,
    informe_por_responsable,
    informe_rango_fechas,
    listar_proximas_entregas,
    listar_vencidas,
    parsear_fecha,
    proximas_entregas,
)
from taskreporter.modelos import Tarea

HOY = date(2026, 10, 17)


def tarea(titulo, responsable, estado, fecha, prioridad="media"):
    return Tarea(titulo, responsable, estado, date.fromisoformat(fecha), prioridad)


class EscenarioBase(unittest.TestCase):
    """Colección mixta reutilizable por varias pruebas."""

    def setUp(self):
        self.tareas = [
            tarea("Vencida abierta", "Ana", "pendiente", "2026-10-10", "alta"),
            tarea("Completada vieja", "Ana", "completada", "2026-10-01"),
            tarea("Es hoy", "Beto", "en_curso", "2026-10-17"),
            tarea("Mañana", "Beto", "pendiente", "2026-10-18", "alta"),
            tarea("Lejana", "Carla", "pendiente", "2026-12-01"),
        ]


class PruebasCalculoBase(EscenarioBase):
    """CP-18, CP-19: coherencia de los conteos."""

    def test_cp18_suma_por_estado_coincide_con_total(self):
        conteo = contar_por_estado(self.tareas)
        self.assertEqual(sum(conteo.values()), len(self.tareas))

    def test_cp19_suma_por_responsable_coincide_con_total(self):
        conteo = contar_por_responsable(self.tareas)
        self.assertEqual(sum(conteo.values()), len(self.tareas))


class PruebasVencidas(EscenarioBase):
    """CP-22 a CP-25: detección de vencidas (RF-05, RF-13, RF-14)."""

    def test_cp22_vencidas_igual_al_calculo_manual(self):
        esperadas = {"Vencida abierta"}
        obtenidas = {t.titulo for t in listar_vencidas(self.tareas, HOY)}
        self.assertEqual(obtenidas, esperadas)

    def test_cp23_sin_vencidas_total_cero_no_es_error(self):
        sin_vencidas = [tarea("Ok", "Ana", "completada", "2026-10-01")]
        resultado = detectar_vencidas(sin_vencidas, HOY)
        self.assertEqual(resultado["total_vencidas"], 0)
        self.assertNotIn("error", resultado)

    def test_cp24_completada_con_fecha_pasada_no_es_vencida(self):
        """RF-13."""
        completada = tarea("Hecha", "Ana", "completada", "2020-01-01")
        self.assertFalse(completada.esta_vencida(HOY))
        self.assertNotIn(
            "Hecha", [t.titulo for t in listar_vencidas([completada], HOY)]
        )

    def test_cp25_fecha_igual_a_hoy_no_es_vencida(self):
        """RF-14: la regla es estrictamente anterior."""
        hoy_misma = tarea("Hoy", "Ana", "pendiente", "2026-10-17")
        self.assertFalse(hoy_misma.esta_vencida(HOY))

    def test_orden_ascendente_por_fecha(self):
        """DEC-16: la más vencida primero."""
        tareas = [
            tarea("Reciente", "Ana", "pendiente", "2026-10-16"),
            tarea("Antigua", "Ana", "pendiente", "2026-10-02"),
        ]
        orden = [t.titulo for t in listar_vencidas(tareas, HOY)]
        self.assertEqual(orden, ["Antigua", "Reciente"])


class PruebasProximasEntregas(EscenarioBase):
    """CP-29 a CP-31: horizonte de entregas (RF-06, DEC-14, DEC-15)."""

    def test_cp29_horizonte_inclusive_en_ambos_extremos(self):
        # Con horizonte 1: hoy (incluido) y mañana (incluido)
        entregas = listar_proximas_entregas(self.tareas, HOY, 1)
        self.assertEqual([t.titulo for t in entregas], ["Es hoy", "Mañana"])

    def test_dec14_completadas_excluidas(self):
        entregas = listar_proximas_entregas(self.tareas, HOY, 7)
        self.assertNotIn("Completada vieja", [t.titulo for t in entregas])

    def test_cp30_sin_entregas_total_cero_no_es_error(self):
        solo_lejana = [tarea("Lejana", "Ana", "pendiente", "2027-01-01")]
        resultado = proximas_entregas(solo_lejana, HOY, 7)
        self.assertEqual(resultado["total_entregas"], 0)
        self.assertNotIn("error", resultado)

    def test_cp31_horizonte_no_positivo(self):
        with self.assertRaises(ErrorInformes) as ctx:
            proximas_entregas(self.tareas, HOY, 0)
        self.assertEqual(ctx.exception.codigo, "parametro_invalido")
        with self.assertRaises(ErrorInformes):
            proximas_entregas(self.tareas, HOY, -3)


class PruebasInformes(EscenarioBase):
    """CP-18 a CP-21, CP-26 a CP-28, CP-38: herramientas de informe."""

    def test_informe_completo_trae_las_cuatro_secciones(self):
        """RF-03."""
        informe = informe_completo(self.tareas, HOY)
        for seccion in (
            "seccion_por_estado",
            "seccion_vencidas",
            "seccion_carga_por_responsable",
            "seccion_proximas_entregas",
        ):
            self.assertIn(seccion, informe)

    def test_cp38_todos_los_informes_traen_fecha_referencia(self):
        """RF-12 / DEC-18."""
        informes = [
            informe_completo(self.tareas, HOY),
            informe_por_responsable(self.tareas, "Ana", HOY),
            detectar_vencidas(self.tareas, HOY),
            proximas_entregas(self.tareas, HOY),
            informe_rango_fechas(self.tareas, date(2026, 1, 1), date(2027, 1, 1), HOY),
        ]
        for informe in informes:
            self.assertEqual(informe["fecha_referencia"], HOY.isoformat())

    def test_cp20_sin_coleccion_es_sin_datos(self):
        """RF-16."""
        with self.assertRaises(ErrorInformes) as ctx:
            informe_completo([], HOY)
        self.assertEqual(ctx.exception.codigo, "sin_datos")

    def test_cp21_todas_completadas_vencidas_en_cero(self):
        completadas = [
            tarea("A", "Ana", "completada", "2020-01-01"),
            tarea("B", "Ana", "completada", "2020-01-02"),
        ]
        informe = informe_completo(completadas, HOY)
        self.assertEqual(informe["seccion_vencidas"]["total"], 0)
        self.assertEqual(informe["total_tareas"], 2)

    def test_cp26_total_por_responsable(self):
        informe = informe_por_responsable(self.tareas, "Ana", HOY)
        self.assertEqual(informe["total_responsable"], 2)

    def test_dec13_responsable_sin_tildes_ni_mayusculas(self):
        """"ana" debe encontrar a "Ana" (DEC-13)."""
        informe = informe_por_responsable(self.tareas, "ANA", HOY)
        self.assertEqual(informe["total_responsable"], 2)

    def test_cp27_responsable_inexistente_total_cero_no_es_error(self):
        """RF-15."""
        informe = informe_por_responsable(self.tareas, "Nadie", HOY)
        self.assertEqual(informe["total_responsable"], 0)
        self.assertNotIn("error", informe)

    def test_cp28_responsable_vacio(self):
        with self.assertRaises(ErrorInformes) as ctx:
            informe_por_responsable(self.tareas, "   ", HOY)
        self.assertEqual(ctx.exception.codigo, "responsable_vacio")

    def test_dec17_por_responsable_sin_carga_por_responsable(self):
        informe = informe_por_responsable(self.tareas, "Ana", HOY)
        self.assertNotIn("seccion_carga_por_responsable", informe)


class PruebasRangoFechas(EscenarioBase):
    """CP-32 a CP-36: informe por rango (RF-07)."""

    def test_cp32_tarea_en_fecha_inicio_se_incluye(self):
        informe = informe_rango_fechas(self.tareas, date(2026, 10, 10), date(2026, 10, 11), HOY)
        titulos = [t["titulo"] for t in informe["seccion_vencidas"]["tareas"]]
        self.assertIn("Vencida abierta", titulos)

    def test_cp33_tarea_en_fecha_fin_se_incluye(self):
        informe = informe_rango_fechas(self.tareas, date(2026, 10, 17), date(2026, 10, 17), HOY)
        self.assertEqual(informe["total_en_rango"], 1)

    def test_cp34_inicio_posterior_a_fin(self):
        with self.assertRaises(ErrorInformes) as ctx:
            informe_rango_fechas(
                self.tareas, date(2026, 12, 1), date(2026, 10, 1), HOY
            )
        self.assertEqual(ctx.exception.codigo, "rango_invalido")

    def test_cp35_fecha_no_parseable(self):
        with self.assertRaises(ErrorInformes) as ctx:
            parsear_fecha("ayer", "fecha_inicio")
        self.assertEqual(ctx.exception.codigo, "fecha_invalida")

    def test_cp36_rango_vacio_total_cero(self):
        informe = informe_rango_fechas(self.tareas, date(2030, 1, 1), date(2030, 2, 1), HOY)
        self.assertEqual(informe["total_en_rango"], 0)
        self.assertNotIn("error", informe)


if __name__ == "__main__":
    unittest.main()
