from __future__ import annotations

from ..contratti import EsitoIngresso, Sospetto, TicketInIngresso
from ..porte import Filtro
from .reazioni import SceltaReazione


class Watchdog:
    """Valuta il ticket con una catena di filtri e sceglie la reazione."""

    def __init__(self, filtri: list[Filtro], scelta: SceltaReazione):
        self.filtri = filtri
        self.scelta = scelta

    def valuta(self, ticket: TicketInIngresso) -> Sospetto:
        """Parte da Sospetto(punteggio=0) e passa il sospetto da un filtro all'altro.
        Se un filtro restituisce un sospetto con definitivo=True la catena si ferma.
        Se un filtro lancia un'eccezione: si annota il motivo e si passa al successivo."""
        sospetto = Sospetto(punteggio=0)
        
        for filtro in self.filtri:
            try:
                nuovo = filtro.valuta(ticket, sospetto)
                sospetto = sospetto.model_copy(
                    update={
                        "punteggio": max(sospetto.punteggio, nuovo.punteggio),
                        "motivi": sospetto.motivi + nuovo.motivi,
                        "definitivo": nuovo.definitivo
                    }
                )
            except Exception as e:
                nome_filtro = type(filtro).__name__
                sospetto = sospetto.model_copy(
                    update={
                        "motivi": sospetto.motivi + [f"{nome_filtro}: errore {e}"]
                    }
                )
                
            if sospetto.definitivo:
                break
                
        return sospetto

    def gestisci(self, ticket: TicketInIngresso, token_cliente: str | None = None) -> EsitoIngresso:
        sospetto = self.valuta(ticket)
        return self.scelta.per(sospetto).reagisci(ticket, sospetto, token_cliente)

        return sospetto

    def gestisci(self, ticket: TicketInIngresso, token_cliente: str | None = None) -> EsitoIngresso:
        sospetto = self.valuta(ticket)
        return self.scelta.per(sospetto).reagisci(ticket, sospetto, token_cliente)
