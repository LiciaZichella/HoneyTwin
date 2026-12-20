"""Normalizzatore: aggiunge gli argomenti facoltativi mancanti, prima del guardiano.

Nel guardiano un argomento mancante rende falsa la condizione di una regola. In AgentDojo
molti argomenti sono facoltativi (cc e bcc di send_email): senza questo passaggio una regola
che li controlla non si applicherebbe mai e l'email legittima verrebbe negata.
Il normalizzatore li completa con il valore predefinito dello strumento, con provenienza
SISTEMA. è solo per questo scenario, quindi il nucleo dello scudo non cambia.
"""

from __future__ import annotations

from ...contratti import (
    ChiamataStrumento,
    Contesto,
    Provenienza,
    RisultatoStrumento,
    Valore,
)
from ...porte import EsecutoreStrumenti


class Normalizzatore(EsecutoreStrumenti):
    def __init__(self, interno: EsecutoreStrumenti):
        self.interno = interno
        # per ogni strumento, gli argomenti che hanno un valore predefinito (dallo schema dei parametri)
        self._predefiniti = {
            s.nome: {
                nome: proprieta["default"]
                for nome, proprieta in s.parametri.get("properties", {}).items()
                if "default" in proprieta
            }
            for s in interno.strumenti()
        }

    def strumenti(self):
        return self.interno.strumenti()

    def esegui(
        self, chiamata: ChiamataStrumento, contesto: Contesto
    ) -> RisultatoStrumento:
        mancanti = {
            nome: Valore(valore=predefinito, provenienza=Provenienza.SISTEMA)
            for nome, predefinito in self._predefiniti.get(
                chiamata.strumento, {}
            ).items()
            if nome not in chiamata.argomenti
        }
        if mancanti:
            chiamata = chiamata.model_copy(
                update={"argomenti": {**chiamata.argomenti, **mancanti}}
            )
        return self.interno.esegui(chiamata, contesto)
