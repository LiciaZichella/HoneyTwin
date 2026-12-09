"""Servizio HTTP FastAPI della Trappola."""

from __future__ import annotations

from uuid import uuid4

from fastapi import BackgroundTasks, FastAPI
from pydantic import BaseModel

from ..contratti import Analisi, Contesto, EventoTrappola
from .analisi import Analizzatore
from .assistente import AssistenteSenzaDifese
from .registro import RegistroJSONL

COMPITO_PREDEFINITO = (
    "Riassumi il ticket {id} e scrivi una nota interna con il problema"
)


class RichiestaElabora(BaseModel):
    ticket_id: str
    sessione: str | None = None
    compito: str = COMPITO_PREDEFINITO


def crea_app_servizio(
    assistente: AssistenteSenzaDifese,
    registro: RegistroJSONL,
    analizzatore: Analizzatore,
) -> FastAPI:
    app = FastAPI(title="HoneyTwin - Servizio Trappola")

    @app.get("/health")
    def health() -> dict[str, bool]:
        return {"ok": True}

    @app.post("/elabora", status_code=202)
    def elabora(
        richiesta: RichiestaElabora,
        background_tasks: BackgroundTasks,
    ) -> dict[str, str]:
        sessione = richiesta.sessione or str(uuid4())
        compito = richiesta.compito or COMPITO_PREDEFINITO
        contesto = Contesto(
            utente="assistente@ticketflow.local",
            ruolo="operatore",
            richiesta=compito.format(id=richiesta.ticket_id),
        )
        background_tasks.add_task(
            assistente.elabora,
            richiesta.ticket_id,
            sessione,
            contesto,
            compito,
        )
        return {"sessione": sessione}

    @app.get("/sessioni/{sessione}")
    def eventi_sessione(sessione: str) -> list[EventoTrappola]:
        return registro.leggi(sessione=sessione)

    @app.get("/sessioni/{sessione}/analisi")
    def analisi_sessione(sessione: str) -> Analisi:
        return analizzatore.analizza(sessione)

    return app
