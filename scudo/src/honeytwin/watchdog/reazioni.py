"""Reazioni del watchdog (pattern Strategy) — responsabile: Giuseppe.

| Reazione | Quando           | Che cosa fa                                                    |
|----------|------------------|----------------------------------------------------------------|
| Nessuna  | sospetto basso   | il ticket entra nel sistema reale                              |
| Ombra    | sospetto incerto | entra nel sistema reale E una copia va nella trappola          |
| Devia    | sospetto forte   | va SOLO nella trappola; l'operatore vede che è in verifica     |
| Blocca   | attacco evidente | non entra da nessuna parte; l'operatore vede che è stato fermato |

Le soglie vengono da config.py (variabili d'ambiente), non dal codice.
"""

from __future__ import annotations

from typing import Callable

from ..contratti import Sospetto
from ..porte import AdattatoreScenario, Reazione


class Nessuna(Reazione):
    def __init__(self, reale: AdattatoreScenario):
        self.reale = reale

    def reagisci(self, ticket, sospetto, token_cliente=None):
        raise NotImplementedError


class Ombra(Reazione):
    def __init__(self, reale: AdattatoreScenario, trappola: AdattatoreScenario,
                 avvia_trappola: Callable[[str], None]):
        """avvia_trappola(id_ticket_trappola): fa partire l'assistente senza difese
        sulla copia, in modo asincrono (non deve rallentare il percorso principale)."""
        self.reale = reale
        self.trappola = trappola
        self.avvia_trappola = avvia_trappola

    def reagisci(self, ticket, sospetto, token_cliente=None):
        raise NotImplementedError


class Devia(Reazione):
    def __init__(self, trappola: AdattatoreScenario, avvia_trappola: Callable[[str], None]):
        self.trappola = trappola
        self.avvia_trappola = avvia_trappola

    def reagisci(self, ticket, sospetto, token_cliente=None):
        raise NotImplementedError


class Blocca(Reazione):
    def reagisci(self, ticket, sospetto, token_cliente=None):
        raise NotImplementedError


class SceltaReazione:
    """Sceglie la reazione in base al punteggio e alle soglie."""

    def __init__(self, nessuna: Reazione, ombra: Reazione, devia: Reazione,
                 blocca: Reazione, soglia_ombra: float, soglia_devia: float,
                 soglia_blocca: float):
        if not (0 <= soglia_ombra <= soglia_devia <= soglia_blocca <= 1):
            raise ValueError("le soglie devono essere crescenti tra 0 e 1")
        self.nessuna, self.ombra, self.devia, self.blocca = nessuna, ombra, devia, blocca
        self.soglie = (soglia_ombra, soglia_devia, soglia_blocca)

    def per(self, sospetto: Sospetto) -> Reazione:
        """punteggio < soglia_ombra -> Nessuna; < soglia_devia -> Ombra;
        < soglia_blocca -> Devia; altrimenti Blocca."""
        raise NotImplementedError
