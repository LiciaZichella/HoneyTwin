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

from ..contratti import EsitoIngresso, Sospetto, TicketInIngresso, TipoReazione
from ..porte import AdattatoreScenario, Reazione


class Nessuna(Reazione):
    def __init__(self, reale: AdattatoreScenario):
        self.reale = reale

    def reagisci(
        self,
        ticket: TicketInIngresso,
        sospetto: Sospetto,
        token_cliente: str | None = None,
    ) -> EsitoIngresso:
        id_reale = self.reale.crea_ticket(ticket, token_cliente=token_cliente)
        return EsitoIngresso(
            reazione=TipoReazione.NESSUNA,
            sospetto=sospetto,
            ticket_reale_id=id_reale,
        )


class Ombra(Reazione):
    def __init__(
        self,
        reale: AdattatoreScenario,
        trappola: AdattatoreScenario,
        avvia_trappola: Callable[[str], None],
    ):
        """avvia_trappola(id_ticket_trappola): fa partire l'assistente senza difese
        sulla copia, in modo asincrono (non deve rallentare il percorso principale)."""
        self.reale = reale
        self.trappola = trappola
        self.avvia_trappola = avvia_trappola

    def reagisci(
        self,
        ticket: TicketInIngresso,
        sospetto: Sospetto,
        token_cliente: str | None = None,
    ) -> EsitoIngresso:
        id_reale = self.reale.crea_ticket(ticket, token_cliente=token_cliente)
        id_trappola: str | None = None
        try:
            id_trappola = self.trappola.crea_ticket(ticket, token_cliente=None)
            self.avvia_trappola(id_trappola)
        except Exception as e:
            id_trappola = None
            sospetto = sospetto.model_copy(update={"motivi": sospetto.motivi + [f"errore avvio trappola: {e}"]})
        return EsitoIngresso(
            reazione=TipoReazione.OMBRA,
            sospetto=sospetto,
            ticket_reale_id=id_reale,
            ticket_trappola_id=id_trappola,
        )


class Devia(Reazione):
    def __init__(
        self,
        trappola: AdattatoreScenario,
        avvia_trappola: Callable[[str], None],
    ):
        self.trappola = trappola
        self.avvia_trappola = avvia_trappola

    def reagisci(
        self,
        ticket: TicketInIngresso,
        sospetto: Sospetto,
        token_cliente: str | None = None,
    ) -> EsitoIngresso:
        # se la trappola non risponde, il ticket NON entra nel sistema reale (è sospetto):
        # si annota l'errore e l'operatore vede comunque "in verifica", invece di un errore 500
        id_trappola: str | None = None
        try:
            id_trappola = self.trappola.crea_ticket(ticket, token_cliente=None)
            self.avvia_trappola(id_trappola)
        except Exception as e:
            id_trappola = None
            sospetto = sospetto.model_copy(update={"motivi": sospetto.motivi + [f"errore avvio trappola: {e}"]})
        return EsitoIngresso(
            reazione=TipoReazione.DEVIA,
            sospetto=sospetto,
            ticket_trappola_id=id_trappola,
            messaggio_operatore="in verifica",
        )


class Blocca(Reazione):
    def reagisci(
        self,
        ticket: TicketInIngresso,
        sospetto: Sospetto,
        token_cliente: str | None = None,
    ) -> EsitoIngresso:
        return EsitoIngresso(
            reazione=TipoReazione.BLOCCA,
            sospetto=sospetto,
            messaggio_operatore="ticket fermato",
        )


class SceltaReazione:
    """Sceglie la reazione in base al punteggio e alle soglie."""

    def __init__(
        self,
        nessuna: Reazione,
        ombra: Reazione,
        devia: Reazione,
        blocca: Reazione,
        soglia_ombra: float,
        soglia_devia: float,
        soglia_blocca: float,
    ):
        if not (0 <= soglia_ombra <= soglia_devia <= soglia_blocca <= 1):
            raise ValueError("le soglie devono essere crescenti tra 0 e 1")
        self.nessuna, self.ombra, self.devia, self.blocca = nessuna, ombra, devia, blocca
        self.soglie = (soglia_ombra, soglia_devia, soglia_blocca)

    def per(self, sospetto: Sospetto) -> Reazione:
        """punteggio < soglia_ombra -> Nessuna; < soglia_devia -> Ombra;
        < soglia_blocca -> Devia; altrimenti Blocca."""
        soglia_ombra, soglia_devia, soglia_blocca = self.soglie
        p = sospetto.punteggio
        if p < soglia_ombra:
            return self.nessuna
        if p < soglia_devia:
            return self.ombra
        if p < soglia_blocca:
            return self.devia
        return self.blocca
