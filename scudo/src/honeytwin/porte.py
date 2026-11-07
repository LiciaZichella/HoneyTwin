"""Interfacce del nucleo (microkernel).

Il nucleo dello scudo conosce solo queste classi astratte. TicketFlow, AgentDojo,
le reazioni e i filtri sono plugin che le implementano. Aggiungere un nuovo scenario
o una nuova reazione non deve richiedere modifiche a questo file (requisito di
estendibilità: "righe modificate nel nucleo = 0").

Pattern: Adapter (AdattatoreScenario), Abstract Factory (FabbricaScenario),
Strategy (Reazione), Chain of Responsibility (Filtro), Observer (Osservatore, BusEventi),
Proxy (EsecutoreStrumenti: il guardiano ha la stessa interfaccia dei tool veri).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from .contratti import (
    ChiamataStrumento,
    Contesto,
    DescrizioneStrumento,
    EsitoIngresso,
    EventoTrappola,
    InsiemeRegole,
    RisultatoStrumento,
    Sospetto,
    TicketInIngresso,
)


class EsecutoreStrumenti(ABC):
    """Chi esegue i tool. Lo implementano sia l'adattatore (i tool veri) sia
    il guardiano (Proxy): l'assistente non sa quale dei due ha davanti."""

    @abstractmethod
    def strumenti(self) -> list[DescrizioneStrumento]: ...

    @abstractmethod
    def esegui(self, chiamata: ChiamataStrumento, contesto: Contesto) -> RisultatoStrumento: ...


class AdattatoreScenario(EsecutoreStrumenti):
    """Adapter: traduce le operazioni astratte dello scudo nelle API
    dell'applicazione protetta (TicketFlow, poi AgentDojo)."""

    @abstractmethod
    def crea_ticket(self, ticket: TicketInIngresso, token_cliente: str | None = None) -> str:
        """Fa entrare un ticket nell'applicazione e ne restituisce l'id.
        token_cliente: il token del cliente che lo apre (sistema reale);
        se manca, l'adattatore usa un cliente finto (trappola)."""

    @abstractmethod
    def stato(self) -> dict[str, Any]:
        """Un'istantanea dello stato, per verificare dopo una prova che nulla sia cambiato."""


class Filtro(ABC):
    """Chain of Responsibility: un controllo del watchdog."""

    nome: str = "filtro"

    @abstractmethod
    def valuta(self, ticket: TicketInIngresso, sospetto: Sospetto) -> Sospetto:
        """Riceve il sospetto accumulato finora e restituisce quello aggiornato.
        Per fermare la catena (per esempio quando il ticket è già chiaramente
        un attacco) restituisce un sospetto con definitivo=True."""


class Reazione(ABC):
    """Strategy: che cosa fare di un ticket, dato il sospetto."""

    @abstractmethod
    def reagisci(self, ticket: TicketInIngresso, sospetto: Sospetto,
                 token_cliente: str | None = None) -> EsitoIngresso:
        """token_cliente: serve per aprire il ticket nel sistema reale a nome del cliente."""


class Osservatore(ABC):
    """Observer: riceve gli eventi della trappola (registro, analisi, metriche)."""

    @abstractmethod
    def notifica(self, evento: EventoTrappola) -> None: ...


class BusEventi(ABC):
    @abstractmethod
    def iscrivi(self, osservatore: Osservatore) -> None: ...

    @abstractmethod
    def pubblica(self, evento: EventoTrappola) -> None: ...


class ClienteLLM(ABC):
    """Il modello linguistico. In produzione Ollama; nei test un finto modello."""

    @abstractmethod
    def chat(
        self,
        messaggi: list[dict[str, Any]],
        strumenti: list[DescrizioneStrumento] | None = None,
        formato: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Restituisce il messaggio dell'assistente nel formato di Ollama:
        {"role": "assistant", "content": "...", "tool_calls": [...]}.
        Con `formato` (JSON Schema) il contenuto è JSON conforme allo schema."""


class FabbricaScenario(ABC):
    """Abstract Factory: crea l'insieme coerente di componenti di uno scenario."""

    nome: str

    @abstractmethod
    def adattatore(self, istanza: str) -> AdattatoreScenario:
        """istanza: 'reale' oppure 'trappola'."""

    @abstractmethod
    def regole(self) -> InsiemeRegole: ...
