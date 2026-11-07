"""Pianificatore (Plan-then-Execute, prima metà) — responsabile: Nicola.

Riceve SOLO la richiesta dell'operatore e l'elenco dei tool, mai il testo dei ticket.
Chiede al modello un piano in JSON (output strutturato di Ollama) e lo restituisce
come oggetto Piano immutabile. Da qui in poi i dati letti non possono aggiungere passi.
"""

from __future__ import annotations

from ..contratti import DescrizioneStrumento, Piano, RichiestaOperatore
from ..porte import ClienteLLM


class Pianificatore:
    def __init__(self, llm: ClienteLLM, strumenti: list[DescrizioneStrumento]):
        self.llm = llm
        self.strumenti = strumenti

    def pianifica(self, richiesta: RichiestaOperatore) -> Piano:
        """Da fare:
        1. preparare il prompt di sistema (ruolo, tool disponibili, formato del piano);
        2. chiamare self.llm.chat(..., formato=<JSON Schema dei passi>) SENZA tool:
           il pianificatore propone, non esegue;
        3. validare la risposta con Pydantic e scartare i passi con tool sconosciuti;
        4. gli argomenti scritti dall'operatore hanno provenienza OPERATORE,
           i riferimenti ai passi precedenti diventano Riferimento.
        """
        raise NotImplementedError
