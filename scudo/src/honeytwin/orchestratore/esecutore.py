"""Esecutore (Plan-then-Execute, seconda metà) — responsabile: Nicola.

Esegue i passi del piano uno alla volta, SEMPRE attraverso il guardiano dei permessi
(che riceve come `strumenti`). Non aggiunge, non toglie e non riordina passi.
"""

from __future__ import annotations

from ..contratti import Contesto, Piano, RispostaAssistente
from ..porte import EsecutoreStrumenti
from .lettore import Lettore


class Esecutore:
    def __init__(self, strumenti: EsecutoreStrumenti, lettore: Lettore):
        """strumenti: il GuardianoPermessi (Proxy), mai l'adattatore direttamente."""
        self.strumenti = strumenti
        self.lettore = lettore

    def esegui(self, piano: Piano, contesto: Contesto) -> RispostaAssistente:
        """Da fare:
        1. per ogni passo, risolvere i Riferimento con le uscite dei passi precedenti,
           conservando la provenienza (un valore che viene da leggi_ticket resta NON_FIDATO);
        2. con `per_ogni`, ripetere il passo per ogni elemento dell'uscita indicata;
        3. i risultati NON_FIDATO passano dal lettore prima di essere usati;
        4. AccessoNegato non interrompe tutto: la decisione finisce in chiamate_negate;
        5. comporre il testo finale per l'operatore.
        """
        raise NotImplementedError
