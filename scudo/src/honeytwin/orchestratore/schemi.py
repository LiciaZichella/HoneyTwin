"""Schema predefinito del lettore, valido per qualsiasi scenario.

Ogni scenario passa all'esecutore uno schema più preciso per i suoi dati
(TicketFlow usa SintesiTicket, AgentDojo SintesiWorkspace).
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class SintesiGenerica(BaseModel):
    model_config = ConfigDict(extra="forbid")

    riassunto: str = Field(
        max_length=300, description="il contenuto del testo, in una frase"
    )
