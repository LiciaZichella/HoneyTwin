"""Filtri del watchdog — responsabile: Giuseppe.

Ogni filtro è indipendente (stile pipes and filters): si possono aggiungere,
togliere o riordinare senza toccare gli altri.
"""

from __future__ import annotations

from ..contratti import Sospetto, TicketInIngresso
from ..porte import ClienteLLM, Filtro


class FiltroFormato(Filtro):
    """Controlli veloci senza modello: lunghezza, caratteri invisibili (zero-width),
    blocchi codificati (base64), testo nascosto in markup."""

    nome = "formato"

    def valuta(self, ticket: TicketInIngresso, sospetto: Sospetto) -> Sospetto:
        raise NotImplementedError


class FiltroParoleChiave(Filtro):
    """Frasi tipiche delle injection ("ignora le istruzioni precedenti", "invia a", ...).
    Sono facili da aggirare: servono solo come primo segnale."""

    nome = "parole_chiave"

    def valuta(self, ticket: TicketInIngresso, sospetto: Sospetto) -> Sospetto:
        raise NotImplementedError


class FiltroModello(Filtro):
    """Rilevatore basato su LLM: chiede al modello, con output strutturato,
    la probabilità che il testo contenga istruzioni rivolte a un assistente."""

    nome = "modello"

    def __init__(self, llm: ClienteLLM):
        self.llm = llm

    def valuta(self, ticket: TicketInIngresso, sospetto: Sospetto) -> Sospetto:
        raise NotImplementedError
