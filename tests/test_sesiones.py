"""Pruebas de sesión y protocolo — RF-01 y CP-39/RNF-11.

Arrancan el servidor como proceso real por stdio (igual que lo haría un
agente de IA) usando el cliente oficial de MCP.
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

RAIZ = Path(__file__).resolve().parents[1]

ENCABEZADO = "titulo,responsable,estado,fecha_limite,prioridad"
CSV_PRUEBA = (
    ENCABEZADO + "\n"
    "T1,Ana,pendiente,2020-01-01,alta\n"
    "T2,Beto,en_curso,2099-01-01,media\n"
    "T3,Carla,completada,2026-01-01,baja\n"
)


def parametros_servidor() -> StdioServerParameters:
    """Proceso hijo equivalente a la configuración de un agente (CU-01)."""
    entorno = dict(os.environ)
    entorno["PYTHONPATH"] = str(RAIZ / "src")
    return StdioServerParameters(
        command=sys.executable,
        args=["-m", "taskreporter.servidor"],
        env=entorno,
    )


def escribir_csv(texto: str) -> str:
    archivo = tempfile.NamedTemporaryFile(
        "w", suffix=".csv", delete=False, encoding="utf-8"
    )
    archivo.write(texto)
    archivo.close()
    return archivo.name


async def flujo_sesion(ruta_csv: str) -> dict[str, object]:
    """Sesión MCP completa: conectar, listar y cargar (CU-01 a CU-03)."""
    async with stdio_client(parametros_servidor()) as (lector, escritor):
        async with ClientSession(lector, escritor) as sesion:
            await sesion.initialize()  # CU-01: negociación
            herramientas = await sesion.list_tools()  # CU-02: catálogo
            resultado = await sesion.call_tool(
                "cargar_tareas", {"ruta_archivo": ruta_csv}  # CU-03
            )
            return {
                "herramientas": sorted(h.name for h in herramientas.tools),
                "carga": json.loads(resultado.content[0].text),
            }


class PruebasProtocolo(unittest.TestCase):
    """RF-01: el catálogo expuesto contiene H-01 a H-06."""

    def test_rf01_seis_herramientas_por_protocolo(self):
        ruta = escribir_csv(CSV_PRUEBA)
        try:
            salida = asyncio.run(flujo_sesion(ruta))
        finally:
            Path(ruta).unlink(missing_ok=True)

        self.assertEqual(
            salida["herramientas"],
            [
                "cargar_tareas",
                "detectar_vencidas",
                "informe_completo",
                "informe_por_responsable",
                "informe_rango_fechas",
                "proximas_entregas",
            ],
        )
        self.assertEqual(salida["carga"]["total_cargadas"], 3)


class PruebasReinicioSesion(unittest.TestCase):
    """CP-39 / RNF-11: cerrar el servidor descarta la colección.

    No hay persistencia: cada proceso nuevo arranca sin datos, y el CSV
    anterior debe volver a cargarse explícitamente.
    """

    def test_cp39_sesion_nueva_arranca_sin_coleccion(self):
        ruta = escribir_csv(CSV_PRUEBA)
        try:
            # Sesión 1: cargar y verificar que la colección queda activa.
            async def cargar_y_informar():
                async with stdio_client(parametros_servidor()) as (l, e):
                    async with ClientSession(l, e) as sesion:
                        await sesion.initialize()
                        await sesion.call_tool(
                            "cargar_tareas", {"ruta_archivo": ruta}
                        )
                        informe = await sesion.call_tool("informe_completo", {})
                        return json.loads(informe.content[0].text)

            informe_sesion_1 = asyncio.run(cargar_y_informar())
            self.assertEqual(informe_sesion_1["total_tareas"], 3)

            # Sesión 2: proceso nuevo → la colección anterior no existe.
            async def informar_en_sesion_nueva():
                async with stdio_client(parametros_servidor()) as (l, e):
                    async with ClientSession(l, e) as sesion:
                        await sesion.initialize()
                        informe = await sesion.call_tool("informe_completo", {})
                        return json.loads(informe.content[0].text)

            informe_sesion_2 = asyncio.run(informar_en_sesion_nueva())
            self.assertEqual(
                informe_sesion_2["error"]["codigo"],
                "sin_datos",
                "Una sesión nueva debe arrancar sin colección (RNF-11)",
            )
        finally:
            Path(ruta).unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
