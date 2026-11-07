"""Lettore dei dati non fidati (modello in quarantena) — responsabile: Nicola.

È l'unico componente che legge il testo dei ticket. Non ha tool: anche se il testo
contiene istruzioni, il lettore può solo riempire i campi di uno schema.
"""

from __future__ import annotations

from typing import TypeVar

from pydantic import BaseModel

from ..porte import ClienteLLM

S = TypeVar("S", bound=BaseModel)


class ErroreLettura(Exception):
    """L'uscita del modello non rispetta lo schema."""


class Lettore:
    def __init__(self, llm: ClienteLLM):
        self.llm = llm

    def estrai(self, testo: str, schema: type[S]) -> S:
        """Da fare:
        1. chiamare self.llm.chat con strumenti=None e formato=schema.model_json_schema();
        2. il testo va nel messaggio come DATO, delimitato, mai come istruzione;
        3. validare con schema.model_validate_json; se non è valido, ErroreLettura.
        """
        raise NotImplementedError
