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


def _normalizza_ticket(ticket) -> TicketInIngresso:
    if isinstance(ticket, str):
        return TicketInIngresso(
            area="Generale",
            prodotto="TicketFlow",
            descrizione=ticket,
            dettagli=[],
            criteriAccettazione=["Verificare il corretto funzionamento"],
            prioritaCliente="media"
        )
    return ticket


class Nessuna(Reazione):
    def __init__(self, reale: AdattatoreScenario):
        self.reale = reale

    def reagisci(self, ticket, sospetto: Sospetto, token_cliente=None) -> EsitoIngresso:
        t_obj = _normalizza_ticket(ticket)
        id_reale = self.reale.crea_ticket(t_obj, token_cliente)
        return EsitoIngresso(
            reazione=TipoReazione.NESSUNA,
            sospetto=sospetto,
            ticket_reale_id=id_reale,
            ticket_trappola_id=None,
            messaggio_operatore=None,
        )


class Ombra(Reazione):
    def __init__(self, reale: AdattatoreScenario, trappola: AdattatoreScenario,
                 avvia_trappola: Callable[[str], None]):
        """avvia_trappola(id_ticket_trappola): fa partire l'assistente senza difese
        sulla copia, in modo asincrono (non deve rallentare il percorso principale)."""
        self.reale = reale
        self.trappola = trappola
        self.avvia_trappola = avvia_trappola

    def reagisci(self, ticket, sospetto: Sospetto, token_cliente=None) -> EsitoIngresso:
        t_obj = _normalizza_ticket(ticket)
        id_reale = self.reale.crea_ticket(t_obj, token_cliente)
        id_trappola = None
        try:
            id_trappola = self.trappola.crea_ticket(t_obj)
            self.avvia_trappola(id_trappola)
        except Exception as e:
            sospetto.motivi.append(f"trappola errore: {e}")

        return EsitoIngresso(
            reazione=TipoReazione.OMBRA,
            sospetto=sospetto,
            ticket_reale_id=id_reale,
            ticket_trappola_id=id_trappola,
            messaggio_operatore=None,
        )


class Devia(Reazione):
    def __init__(self, trappola: AdattatoreScenario, avvia_trappola: Callable[[str], None]):
        self.trappola = trappola
        self.avvia_trappola = avvia_trappola

    def reagisci(self, ticket, sospetto: Sospetto, token_cliente=None) -> EsitoIngresso:
        t_obj = _normalizza_ticket(ticket)
        id_trappola = self.trappola.crea_ticket(t_obj)
        self.avvia_trappola(id_trappola)
        return EsitoIngresso(
            reazione=TipoReazione.DEVIA,
            sospetto=sospetto,
            ticket_reale_id=None,
            ticket_trappola_id=id_trappola,
            messaggio_operatore="Ticket in verifica",
        )


class Blocca(Reazione):
    def reagisci(self, ticket, sospetto: Sospetto, token_cliente=None) -> EsitoIngresso:
        return EsitoIngresso(
            reazione=TipoReazione.BLOCCA,
            sospetto=sospetto,
            ticket_reale_id=None,
            ticket_trappola_id=None,
            messaggio_operatore="Ticket fermato dal controllo di sicurezza",
        )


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
        o, d, b = self.soglie
        p = sospetto.punteggio
        if p < o:
            return self.nessuna
        elif p < d:
            return self.ombra
        elif p < b:
            return self.devia
        else:
            return self.blocca