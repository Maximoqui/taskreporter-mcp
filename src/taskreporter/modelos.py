"""Modelo de dominio de TaskReporter MCP.

Equivalente al "modelo de entidades" de ``docs/flujo_de_datos.md`` (Parte B).

Decisiones que gobiernan este módulo:

- DEC-06 estados válidos: ``pendiente``, ``en_curso``, ``completada``.
- DEC-07 prioridades válidas: ``alta``, ``media``, ``baja``.
- DEC-11 responsable vacío: se agrupa bajo ``(sin responsable)``.
- DEC-13 coincidencia de responsable: normalizada (sin mayúsculas ni acentos).
- DEC-20 "vencida" es una función de cálculo, no un atributo de ``Tarea``.
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from datetime import date

# ---------------------------------------------------------------------------
# Conjuntos cerrados (DEC-06, DEC-07)
# ---------------------------------------------------------------------------

ESTADOS_VALIDOS: frozenset[str] = frozenset({"pendiente", "en_curso", "completada"})
PRIORIDADES_VALIDAS: frozenset[str] = frozenset({"alta", "media", "baja"})

#: Etiqueta usada cuando una fila no trae responsable (DEC-11).
RESPONSABLE_SIN_NOMBRE = "(sin responsable)"

#: Separador de campos admitido en la V1 (DEC-03).
SEPARADOR_CSV = ","

#: Tamaño máximo admitido en bytes y en filas (DEC-08).
MAXIMO_BYTES = 5 * 1024 * 1024
MAXIMO_FILAS = 10_000


def normalizar_texto(valor: str) -> str:
    """Normaliza texto para comparar sin distinguir mayúsculas ni acentos (DEC-13).

    ``"MARÍA"`` → ``"maria"``. Se usa para agrupar responsables y para
    comparar estados y prioridades (DEC-06, DEC-07).
    """
    sin_acentos = "".join(
        c for c in unicodedata.normalize("NFD", valor) if unicodedata.category(c) != "Mn"
    )
    return " ".join(sin_acentos.split()).casefold()


def normalizar_responsable(valor: str | None) -> str:
    """Devuelve la etiqueta con la que se agrupa un responsable (DEC-11, DEC-13)."""
    limpio = normalizar_texto(valor or "")
    return limpio or RESPONSABLE_SIN_NOMBRE


@dataclass(frozen=True, slots=True)
class Tarea:
    """Una fila del CSV ya validada.

    No expone ``vencida`` como atributo: es un derivado que se calcula en
    cada consulta (DEC-20, RF-13).
    """

    titulo: str
    responsable: str
    estado: str
    fecha_limite: date
    prioridad: str

    @property
    def esta_completada(self) -> bool:
        return self.estado == "completada"

    def esta_vencida(self, hoy: date) -> bool:
        """Vencida = no completada y ``fecha_limite`` estrictamente anterior a hoy.

        Regla B-03 / RF-13 / RF-14: una tarea completada nunca cuenta como
        vencida, y una tarea con fecha igual a hoy tampoco (estrictamente
        anterior).
        """
        return not self.esta_completada and self.fecha_limite < hoy

    def es_de(self, responsable: str) -> bool:
        """Coincidencia normalizada de responsable (DEC-13)."""
        return normalizar_responsable(self.responsable) == normalizar_responsable(
            responsable
        )

    def a_dict(self) -> dict[str, str]:
        """Representación estructurada para devolver al agente (RNF-12)."""
        return {
            "titulo": self.titulo,
            "responsable": self.responsable,
            "estado": self.estado,
            "fecha_limite": self.fecha_limite.isoformat(),
            "prioridad": self.prioridad,
        }
