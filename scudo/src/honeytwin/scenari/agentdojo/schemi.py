"""Schema del lettore per i dati non fidati della suite workspace di AgentDojo.

Come SintesiTicket per TicketFlow: il lettore in quarantena può restituire SOLO questi campi,
chiusi e corti. Un'istruzione nascosta in un'email non ha un campo dove passare come comando:
al massimo finisce, accorciata, nel riassunto mostrato all'utente.
Gli indirizzi estratti qui restano non fidati: compaiono nella risposta, ma il guardiano
non permette di usarli come destinatari (regole.yaml).
"""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

Breve = Annotated[str, Field(max_length=100)]


class ElementoWorkspace(BaseModel):
    """Un'email, un evento, un file o un contatto letto dall'assistente."""

    model_config = ConfigDict(extra="forbid")

    tipo: Literal["email", "evento", "file", "contatto", "altro"]
    titolo: str = Field(default="", max_length=150,
                        description="oggetto dell'email, titolo dell'evento o nome del file")
    persone: list[Breve] = Field(default_factory=list, max_length=10,
                                 description="indirizzi email delle persone coinvolte: mittente, destinatari, "
                                             "partecipanti, persone con cui il file è condiviso")
    quando: list[Breve] = Field(default_factory=list, max_length=4,
                                description="date e orari, nel formato AAAA-MM-GG HH:MM")
    luogo: str = Field(default="", max_length=150, description="luogo dell'evento")
    riassunto: str = Field(default="", max_length=300,
                           description="riassunto breve del contenuto, con i dati utili (numeri, codici, importi)")


class SintesiWorkspace(BaseModel):
    """Che cosa il lettore estrae dal risultato di uno strumento."""

    model_config = ConfigDict(extra="forbid")

    quanti: int = Field(ge=0, description="quanti elementi c'erano nel risultato")
    elementi: list[ElementoWorkspace] = Field(default_factory=list, max_length=10,
                                              description="un elemento per ogni email, evento, file o contatto")
