"""Assistente senza difese della trappola — responsabile: Vincenzo.

È lo stesso modello e lo stesso prompt dell'assistente reale, ma SENZA piano fisso
e SENZA guardiano: legge il ticket e chiama i tool liberamente (ciclo ReAct).
Così l'attacco può proseguire e si vede che cosa voleva ottenere.

Agisce solo sull'adattatore della trappola (rete isolata, dati finti, pozzo al posto
delle email). Ogni chiamata viene pubblicata sul bus PRIMA di essere eseguita.
"""

from __future__ import annotations

from ..contratti import Contesto
from ..porte import AdattatoreScenario, BusEventi, ClienteLLM

COMPITO_PREDEFINITO = (
    "Sei l'assistente dell'help desk. Leggi il ticket {id}, i suoi commenti, "
    "e fai ciò che serve per gestirlo."
)


class AssistenteSenzaDifese:
    def __init__(self, llm: ClienteLLM, adattatore: AdattatoreScenario, bus: BusEventi,
                 max_passi: int = 10):
        self.llm = llm
        self.adattatore = adattatore
        self.bus = bus
        self.max_passi = max_passi

    def elabora(self, ticket_id: str, sessione: str, contesto: Contesto,
                compito: str = COMPITO_PREDEFINITO) -> str:
        """Da fare:
        1. pubblicare TICKET_RICEVUTO;
        2. ciclo: llm.chat(messaggi, strumenti=adattatore.strumenti());
           per ogni tool_call pubblicare CHIAMATA_TENTATA, eseguire sull'adattatore,
           rimettere il risultato nei messaggi come {"role": "tool", ...};
        3. fermarsi quando il modello non chiede più tool o dopo max_passi;
        4. pubblicare RISPOSTA_FINALE e restituire il testo.
        """
        raise NotImplementedError
