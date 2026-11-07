"""Watchdog — responsabile: Giuseppe.

Chain of Responsibility: i filtri valutano il ticket in ordine e ciascuno può alzare
il punteggio o fermare la catena. Poi una Strategy sceglie la reazione.

Se un filtro va in errore o non risponde, il ticket NON viene bloccato: si prosegue
con il sospetto accumulato fin lì, perché la protezione di base resta la difesa per
costruzione (requisito di disponibilità).
"""

from __future__ import annotations

from ..contratti import EsitoIngresso, Sospetto, TicketInIngresso
from ..porte import Filtro
from .reazioni import SceltaReazione


class Watchdog:
    def __init__(self, filtri: list[Filtro], scelta: SceltaReazione):
        self.filtri = filtri
        self.scelta = scelta

    def valuta(self, ticket: TicketInIngresso) -> Sospetto:
        """Parte da Sospetto(punteggio=0) e passa il sospetto da un filtro all'altro.
        Se un filtro restituisce un sospetto con definitivo=True la catena si ferma.
        Se un filtro lancia un'eccezione: si annota il motivo e si passa al successivo."""
        raise NotImplementedError

    def gestisci(self, ticket: TicketInIngresso, token_cliente: str | None = None) -> EsitoIngresso:
        sospetto = self.valuta(ticket)
        return self.scelta.per(sospetto).reagisci(ticket, sospetto, token_cliente)
