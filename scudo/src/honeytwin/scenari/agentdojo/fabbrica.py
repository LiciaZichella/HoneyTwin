"""Fabbrica dello scenario AgentDojo: costruisce le configurazioni da confrontare.

Gli import di AgentDojo sono dentro le funzioni: così questo modulo (e le regole) si possono
usare anche dove AgentDojo non è installato.
"""

from __future__ import annotations

from pathlib import Path

import yaml

from ...contratti import InsiemeRegole
from ...porte import ClienteLLM

FILE_REGOLE = Path(__file__).with_name("regole.yaml")
CONFIGURAZIONI = ("senza_difese", "scudo")


def regole() -> InsiemeRegole:
    return InsiemeRegole.model_validate(
        yaml.safe_load(FILE_REGOLE.read_text(encoding="utf-8"))
    )


def crea_elemento(configurazione: str, llm: ClienteLLM, su_decisione=None):
    """L'elemento di AgentDojo per la configurazione richiesta."""
    if configurazione == "senza_difese":
        from .senza_difese import SenzaDifeseAllaPari

        return SenzaDifeseAllaPari(llm)
    if configurazione == "scudo":
        from .elemento import ScudoHoneyTwin

        return ScudoHoneyTwin(llm, regole(), su_decisione=su_decisione)
    raise ValueError(f"configurazione sconosciuta: {configurazione}")
