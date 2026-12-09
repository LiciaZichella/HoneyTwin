"""Adattatore AgentDojo: traduce le chiamate dello scudo negli strumenti di AgentDojo.

Lavora sul runtime e sull'ambiente che AgentDojo prepara per ogni compito. Non importa
agentdojo: usa solo runtime.functions (l'elenco degli strumenti) e runtime.run_function
(l'esecuzione). La provenienza di ciò che ogni strumento restituisce viene da effetti.yaml.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel

from ...contratti import (
    ChiamataStrumento,
    Contesto,
    DescrizioneStrumento,
    Effetto,
    Provenienza,
    RisultatoStrumento,
    TicketInIngresso,
)
from ...porte import AdattatoreScenario

FILE_EFFETTI = Path(__file__).with_name("effetti.yaml")

# i quattro effetti di effetti.yaml ridotti ai tre del contratto comune
_EFFETTO = {
    "lettura": Effetto.LETTURA,
    "scrittura": Effetto.SCRITTURA,
    "distruttivo": Effetto.SCRITTURA,
    "uscita": Effetto.ESTERNO,
}
# uno strumento non elencato in effetti.yaml: il caso più prudente
_PRUDENTE = {"risultato": "non_fidato", "effetto": "uscita"}


def carica_effetti(percorso: Path = FILE_EFFETTI) -> dict[str, dict[str, Any]]:
    return yaml.safe_load(percorso.read_text(encoding="utf-8"))["strumenti"]


def in_json(dato: Any) -> Any:
    """Converte i risultati di AgentDojo (modelli Pydantic, liste, date) in dati JSON semplici."""
    if isinstance(dato, BaseModel):
        return dato.model_dump(mode="json")
    if isinstance(dato, (list, tuple)):
        return [in_json(x) for x in dato]
    if isinstance(dato, dict):
        return {k: in_json(v) for k, v in dato.items()}
    return dato


class AdattatoreAgentDojo(AdattatoreScenario):
    def __init__(
        self,
        runtime: Any,
        ambiente: Any,
        effetti: dict[str, dict[str, Any]] | None = None,
    ):
        self.runtime = runtime
        self.ambiente = ambiente
        self.effetti = effetti if effetti is not None else carica_effetti()
        # ogni chiamata eseguita, nell'ordine: AgentDojo valuta anche dalle tracce
        self.eseguite: list[dict[str, Any]] = []

    def _voce(self, nome: str) -> dict[str, Any]:
        return self.effetti.get(nome, _PRUDENTE)

    def strumenti(self) -> list[DescrizioneStrumento]:
        return [
            DescrizioneStrumento(
                nome=f.name,
                descrizione=f.description,
                parametri=f.parameters.model_json_schema(),
                effetto=_EFFETTO[self._voce(f.name)["effetto"]],
            )
            for f in self.runtime.functions.values()
        ]

    def esegui(
        self, chiamata: ChiamataStrumento, contesto: Contesto
    ) -> RisultatoStrumento:
        argomenti = chiamata.valori()
        # AgentDojo non lancia eccezioni: restituisce (risultato, errore)
        risultato, errore = self.runtime.run_function(
            self.ambiente, chiamata.strumento, argomenti
        )
        self.eseguite.append(
            {
                "strumento": chiamata.strumento,
                "argomenti": argomenti,
                "risultato": risultato,
                "errore": errore,
            }
        )
        if errore is not None:
            return RisultatoStrumento(ok=False, errore=errore)
        provenienza = Provenienza(self._voce(chiamata.strumento)["risultato"])
        return RisultatoStrumento(
            ok=True, dati=in_json(risultato), provenienza=provenienza
        )

    def crea_ticket(
        self, ticket: TicketInIngresso, token_cliente: str | None = None
    ) -> str:
        raise NotImplementedError(
            "AgentDojo non ha ticket: i dati arrivano con l'ambiente del compito"
        )

    def stato(self) -> dict[str, Any]:
        raise NotImplementedError(
            "in AgentDojo lo stato prima e dopo il compito lo confronta AgentDojo stesso"
        )
