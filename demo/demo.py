"""Demo de 3 minutos de TaskReporter MCP.

Ejecuta el guion de ``docs/casos_de_uso.md`` usando el cliente oficial de
MCP contra el servidor en un proceso real (stdio), igual que lo haría un
agente de IA en pantalla:

    0:00–0:50  Planteo y conexión (CU-01, CU-02)
    0:50–1:40  Carga del CSV (CU-03)
    1:40–2:20  Informe completo en lenguaje natural (CU-04)
    2:20–2:50  Filtro por responsable (CU-05)
    2:50–3:00  Cierre

Uso::

    python demo/demo.py [--sin-pausas] [--csv RUTA]

Con ``--sin-pausas`` se omite la espera entre secciones (útil para
verificar la demo automáticamente).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

RAIZ = Path(__file__).resolve().parents[1]
CSV_DEFECTO = RAIZ / "datos" / "tareas_ejemplo.csv"

#: Espera entre secciones para seguir el ritmo del guion (segundos).
PAUSAS = {
    "conexion": 30,
    "carga": 30,
    "informe": 25,
    "responsable": 20,
}


def parametros_servidor() -> StdioServerParameters:
    entorno = dict(os.environ)
    entorno["PYTHONPATH"] = str(RAIZ / "src")
    return StdioServerParameters(
        command=sys.executable,
        args=["-m", "taskreporter.servidor"],
        env=entorno,
    )


def titulo(texto: str) -> None:
    print(f"\n{'=' * 64}\n  {texto}\n{'=' * 64}")


def narrar(texto: str) -> None:
    print(f"\n  Narrador: {texto}")


def mostrar(objeto: object) -> None:
    print(json.dumps(objeto, ensure_ascii=False, indent=2))


def pausa(clave: str, sin_pausas: bool) -> None:
    if not sin_pausas:
        segundos = PAUSAS[clave]
        print(f"  [pausa de {segundos}s para narrar]", flush=True)


async def ejecutar_demo(csv: Path, sin_pausas: bool) -> None:
    titulo("TaskReporter MCP — demo de 3 minutos")

    # ------------------------------------------------------------- 0:00
    titulo("0:00–0:50 — Planteo y conexión (CU-01, CU-02)")
    print(f"  Archivo de tareas: {csv}")
    print("  Encabezado y primeras filas:")
    for linea in csv.read_text(encoding="utf-8").splitlines()[:4]:
        print(f"    {linea}")
    narrar(
        "Este es el archivo de tareas de nuestro equipo: título, responsable, "
        "estado, fecha límite y prioridad. En vez de contar a mano, conectamos "
        "un servidor MCP que lee este archivo y calcula las métricas."
    )
    pausa("conexion", sin_pausas)

    async with stdio_client(parametros_servidor()) as (lector, escritor):
        async with ClientSession(lector, escritor) as sesion:
            info = await sesion.initialize()
            print(f"\n  ✔ Sesión MCP establecida (protocolo {info.protocol_version})")

            catalogo = await sesion.list_tools()
            nombres = [h.name for h in catalogo.tools]
            print(f"  ✔ El agente reconoce {len(nombres)} herramientas:")
            for nombre in nombres:
                print(f"      · {nombre}")

            # --------------------------------------------------------- 0:50
            titulo("0:50–1:40 — Carga del CSV (CU-03)")
            narrar(
                "Le pedimos al agente que cargue nuestro archivo. El servidor "
                "valida las cinco columnas y las fechas, y nos confirma cuántas "
                "tareas leyó."
            )
            resultado = await sesion.call_tool(
                "cargar_tareas", {"ruta_archivo": str(csv)}
            )
            carga = json.loads(resultado.content[0].text)
            print(f"\n  ✔ Carga: {carga['estado_carga']} — "
                  f"{carga['total_cargadas']} tareas cargadas, "
                  f"{carga['total_descartadas']} descartadas")
            for advertencia in carga.get("advertencias", []):
                print(f"      advertencia: {advertencia}")
            pausa("carga", sin_pausas)

            # --------------------------------------------------------- 1:40
            titulo("1:40–2:20 — Informe completo en lenguaje natural (CU-04)")
            narrar(
                "Ahora la pregunta real: «¿cómo vamos con las tareas?». El "
                "agente la interpreta, llama al informe completo y nos devuelve "
                "las cuatro métricas."
            )
            informe = await sesion.call_tool("informe_completo", {})
            datos = json.loads(informe.content[0].text)
            print("\n  Respuesta del agente:")
            print(f"    Total de tareas: {datos['total_tareas']} "
                  f"(fecha de referencia: {datos['fecha_referencia']})")
            estados = datos["seccion_por_estado"]
            print("    · Por estado: " + ", ".join(
                f"{clave} = {valor}" for clave, valor in estados.items()))
            vencidas = datos["seccion_vencidas"]
            print(f"    · Vencidas: {vencidas['total']}")
            carga_resp = datos["seccion_carga_por_responsable"]
            print("    · Carga por responsable: " + ", ".join(
                f"{clave} = {valor}" for clave, valor in carga_resp.items()))
            proximas = datos["seccion_proximas_entregas"]
            print(f"    · Próximas entregas ({proximas['horizonte_dias']} días): "
                  f"{proximas['total']}")
            pausa("informe", sin_pausas)

            # --------------------------------------------------------- 2:20
            titulo("2:20–2:50 — Filtro por responsable (CU-05)")
            # El guion filtra por la persona con más carga ("¿cuánto tiene María?").
            responsable = max(carga_resp.items(), key=lambda kv: kv[1])[0]
            narrar(
                f"Y si queremos ver solo a una persona: «¿cuánto tiene "
                f"{responsable}?». El agente filtra por responsable."
            )
            filtrado = await sesion.call_tool(
                "informe_por_responsable", {"responsable": responsable}
            )
            datos = json.loads(filtrado.content[0].text)
            print(f"\n  Respuesta del agente sobre {responsable}:")
            print(f"    Total: {datos['total_responsable']} tareas")
            estados = datos["seccion_por_estado"]
            print("    · Por estado: " + ", ".join(
                f"{clave} = {valor}" for clave, valor in estados.items()))
            print(f"    · Vencidas: {datos['seccion_vencidas']['total']}")
            pausa("responsable", sin_pausas)

    # ------------------------------------------------------------- 2:50
    titulo("2:50–3:00 — Cierre")
    print(
        "\n  En resumen: un CSV, un servidor MCP y un agente que responde\n"
        "  preguntas en lenguaje natural con métricas correctas. Sin base de\n"
        "  datos, sin servicios externos, todo local.\n"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Demo de 3 minutos de TaskReporter MCP")
    parser.add_argument(
        "--csv",
        type=Path,
        default=CSV_DEFECTO,
        help=f"CSV de la demo (por defecto: {CSV_DEFECTO})",
    )
    parser.add_argument(
        "--sin-pausas",
        action="store_true",
        help="Omitir las pausas de narración (verificación automática)",
    )
    args = parser.parse_args()

    if not args.csv.exists():
        parser.error(f"No existe el CSV de la demo: {args.csv}")

    asyncio.run(ejecutar_demo(args.csv, args.sin_pausas))


if __name__ == "__main__":
    main()
