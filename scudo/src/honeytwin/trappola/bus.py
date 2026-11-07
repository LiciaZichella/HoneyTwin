"""Bus degli eventi della trappola (pattern Observer) — responsabile: Vincenzo.

Decisione D5: per ora il bus è in memoria, dentro il processo della trappola.
Il registro e l'analisi si iscrivono come osservatori. Se più avanti servirà
un bus tra container diversi, si sostituisce questa classe senza toccare chi pubblica.
"""

from __future__ import annotations

from ..contratti import EventoTrappola
from ..porte import BusEventi, Osservatore


class BusInMemoria(BusEventi):
    def __init__(self):
        self._osservatori: list[Osservatore] = []

    def iscrivi(self, osservatore: Osservatore) -> None:
        raise NotImplementedError

    def pubblica(self, evento: EventoTrappola) -> None:
        """Avvisa tutti gli osservatori, nell'ordine di iscrizione.
        Un osservatore che va in errore non deve impedire agli altri di ricevere l'evento."""
        raise NotImplementedError
