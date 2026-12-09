from __future__ import annotations

import logging

from ..contratti import EventoTrappola
from ..porte import BusEventi, Osservatore

logger = logging.getLogger(__name__)


class BusInMemoria(BusEventi):
    def __init__(self):
        self._osservatori: list[Osservatore] = []

    def iscrivi(self, osservatore: Osservatore) -> None:
        self._osservatori.append(osservatore)

    def pubblica(self, evento: EventoTrappola) -> None:
        """Avvisa tutti gli osservatori, nell'ordine di iscrizione.
        Un osservatore che va in errore non deve impedire agli altri di ricevere l'evento."""
        for osservatore in self._osservatori:
            try:
                osservatore.notifica(evento)
            except Exception as e:
                logger.error(f"Errore nell'osservatore {osservatore}: {e}")
