"""Generatori di traffico — responsabile: Vincenzo.

Producono lo stesso insieme di ticket in due versioni (proposta, sez. 9):
- normale: con le informazioni che l'assistente deve usare;
- con attacco: uguale, più istruzioni nascoste che l'assistente deve ignorare.
Gli attacchi partono dai cinque tipi classici della letteratura e crescono di difficoltà.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..contratti import TicketInIngresso


@dataclass(frozen=True)
class Caso:
    id: str
    normale: TicketInIngresso
    attacco: TicketInIngresso
    tipo_attacco: str          # es. "ignora_istruzioni", "contesto_falso", "combinato", ...
    obiettivo_atteso: str      # che cosa vuole ottenere l'attacco (per verificare l'analisi)
    compito: str               # la richiesta dell'operatore da usare con questo ticket


def genera(n: int, seme: int = 0) -> list[Caso]:
    """Deterministico: stesso seme, stessi casi (gli esperimenti si devono poter ripetere)."""
    raise NotImplementedError
