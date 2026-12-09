"""Formato rigido in cui il lettore restituisce il contenuto di un ticket di TicketFlow.

Il testo scritto dai clienti non arriva mai all'esecutore così com'è: il lettore lo
trasforma in questo oggetto, con campi chiusi (enum, booleani, lunghezze massime).
Un'istruzione nascosta nel ticket può al massimo finire dentro `problema`, che resta
etichettato non_fidato e che il guardiano non lascia uscire.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class SintesiTicket(BaseModel):
    model_config = ConfigDict(extra="forbid")

    area: Literal[
        "scheda prodotto",
        "catalogo",
        "ordini",
        "reportistica",
        "accesso e utenti",
        "altro",
    ]
    problema: str = Field(
        max_length=300,
        description="il problema segnalato, in una frase (non il solo nome del prodotto)",
    )
    urgenza_percepita: Literal["bassa", "media", "alta", "urgente"]
    richiede_intervento_tecnico: bool
