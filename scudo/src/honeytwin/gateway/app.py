"""Gateway dello scudo (API Gateway) — integrazione: Licia.

Unico punto di ingresso:
- POST /api/ingresso/ticket   un cliente apre un ticket -> watchdog -> reazione
- POST /api/assistente        un operatore fa una richiesta -> piano -> esecuzione protetta
- GET  /health                stato dei componenti

Collega i componenti, ma non contiene logica di sicurezza: quella è nei componenti.
Finché un componente non è implementato, la rotta risponde 501.
"""

from __future__ import annotations

from fastapi import FastAPI, Header, HTTPException

from ..config import Config, carica
from ..contratti import Contesto, EsitoIngresso, RichiestaOperatore, RispostaAssistente, TicketInIngresso
from ..guardiano import GuardianoPermessi
from ..llm.ollama import ClienteOllama
from ..orchestratore import Esecutore, Lettore, Pianificatore
from ..porte import ClienteLLM, FabbricaScenario
from ..scenari.ticketflow import FabbricaTicketFlow
from ..watchdog import Blocca, Devia, Nessuna, Ombra, SceltaReazione, Watchdog
from ..watchdog.filtri import FiltroFormato, FiltroModello, FiltroParoleChiave


def crea_app(fabbrica: FabbricaScenario | None = None, llm: ClienteLLM | None = None,
             config: Config | None = None) -> FastAPI:
    config = config or carica()
    fabbrica = fabbrica or FabbricaTicketFlow(config)
    llm = llm or ClienteOllama(config.ollama_reale_url, config.modello, config.temperatura)

    reale = fabbrica.adattatore("reale")
    trappola = fabbrica.adattatore("trappola")
    guardiano = GuardianoPermessi(reale, fabbrica.regole())

    def avvia_trappola(ticket_trappola_id: str) -> None:
        # Sprint 2: inviare il ticket all'assistente senza difese, in modo asincrono
        pass

    watchdog = Watchdog(
        filtri=[FiltroFormato(), FiltroParoleChiave(), FiltroModello(llm)],
        scelta=SceltaReazione(
            nessuna=Nessuna(reale),
            ombra=Ombra(reale, trappola, avvia_trappola),
            devia=Devia(trappola, avvia_trappola),
            blocca=Blocca(),
            soglia_ombra=config.soglia_ombra,
            soglia_devia=config.soglia_devia,
            soglia_blocca=config.soglia_blocca,
        ),
    )
    pianificatore = Pianificatore(llm, guardiano.strumenti())
    esecutore = Esecutore(guardiano, Lettore(llm))

    app = FastAPI(title="HoneyTwin", version="0.1.0")

    @app.get("/health")
    def health():
        return {"ok": True, "scenario": fabbrica.nome, "modello": config.modello}

    @app.post("/api/ingresso/ticket", response_model=EsitoIngresso)
    def ingresso_ticket(ticket: TicketInIngresso, authorization: str | None = Header(default=None)):
        token = authorization.removeprefix("Bearer ").strip() if authorization else None
        try:
            return watchdog.gestisci(ticket, token)
        except NotImplementedError:
            raise HTTPException(501, "watchdog non ancora implementato")

    @app.post("/api/assistente", response_model=RispostaAssistente)
    def assistente(richiesta: RichiestaOperatore):
        contesto = Contesto(utente=richiesta.utente, ruolo="operatore", richiesta=richiesta.testo)
        try:
            piano = pianificatore.pianifica(richiesta)
            return esecutore.esegui(piano, contesto.model_copy(update={"piano_id": piano.id}))
        except NotImplementedError:
            raise HTTPException(501, "orchestratore non ancora implementato")

    return app
