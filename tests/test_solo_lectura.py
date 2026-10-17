"""Pruebas de solo lectura — CE-07/RNF-10 y CE-08.

El servidor TaskReporter es de solo lectura (RIES-07): nunca modifica el
CSV original y nunca abre una ruta distinta de la indicada por el usuario.
"""

from __future__ import annotations

import hashlib
import re
import tempfile
import unittest
from datetime import date
from pathlib import Path

from taskreporter.carga import cargar_tareas
from taskreporter.informes import (
    detectar_vencidas,
    informe_completo,
    informe_por_responsable,
    informe_rango_fechas,
    proximas_entregas,
)

PAQUETE = Path(__file__).resolve().parents[1] / "src" / "taskreporter"

ENCABEZADO = "titulo,responsable,estado,fecha_limite,prioridad"
CSV_PRUEBA = (
    ENCABEZADO + "\n"
    "T1,Ana,pendiente,2020-01-01,alta\n"
    "T2,Beto,en_curso,2099-01-01,media\n"
    "T3,Carla,completada,2026-01-01,baja\n"
)


def hash_sha256(ruta: str) -> str:
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


class PruebasCsvIntacto(unittest.TestCase):
    """CE-07 / RNF-10: el hash del CSV es idéntico antes y después de la sesión."""

    def test_ce07_csv_intacto_tras_sesion_completa(self):
        archivo = tempfile.NamedTemporaryFile(
            "w", suffix=".csv", delete=False, encoding="utf-8"
        )
        archivo.write(CSV_PRUEBA)
        archivo.close()

        try:
            ruta = archivo.name
            hash_antes = hash_sha256(ruta)
            estado_antes = Path(ruta).stat()

            # Sesión completa: carga + las 5 herramientas de informe.
            resultado = cargar_tareas(ruta)
            hoy = date.today()
            informe_completo(resultado.tareas, hoy)
            informe_por_responsable(resultado.tareas, "Ana", hoy)
            detectar_vencidas(resultado.tareas, hoy)
            proximas_entregas(resultado.tareas, hoy)
            informe_rango_fechas(
                resultado.tareas, date(2000, 1, 1), date(2100, 1, 1), hoy
            )

            self.assertEqual(hash_antes, hash_sha256(ruta), "El CSV original cambió")
            estado_despues = Path(ruta).stat()
            self.assertEqual(
                estado_antes.st_mtime_ns,
                estado_despues.st_mtime_ns,
                "El CSV original fue tocado",
            )
        finally:
            Path(archivo.name).unlink(missing_ok=True)


class PruebasRutasPermitidas(unittest.TestCase):
    """CE-08: el sistema no lee ninguna ruta distinta de la indicada.

    Verificación por revisión de código automatizada: solo ``carga.py``
    (el punto único de acceso al disco, RNF-02/B-08) contiene operaciones
    de lectura/escritura de archivos, y las demás capas no tocan el disco.
    """

    PATRON_DISCO = re.compile(
        r"\bopen\s*\(|read_text|read_bytes|write_text|write_bytes|"
        r"unlink|rename|mkdir|shutil|os\.remove|tempfile",
        re.IGNORECASE,
    )

    def test_ce08_solo_carga_py_toca_el_disco(self):
        for archivo in sorted(PAQUETE.glob("*.py")):
            contenido = archivo.read_text(encoding="utf-8")
            coincide = self.PATRON_DISCO.search(contenido)
            if archivo.name == "carga.py":
                self.assertIsNotNone(
                    coincide,
                    "carga.py debería contener la lectura del archivo (punto único)",
                )
            else:
                self.assertIsNone(
                    coincide,
                    f"{archivo.name} contiene operaciones de disco; "
                    "solo carga.py puede acceder a archivos (RNF-02)",
                )


if __name__ == "__main__":
    unittest.main()
