"""Gateway dello scudo: l'unico punto di ingresso.

POST /api/ingresso/ticket: un cliente apre un ticket, il watchdog lo valuta e sceglie la reazione.
POST /api/assistente: un operatore fa una richiesta, che diventa un piano eseguito attraverso il guardiano.
GET /health: stato dei componenti.

Qui i componenti vengono solo collegati: i controlli di sicurezza stanno nei componenti.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Literal

import httpx
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from ..config import Config, carica
from ..contratti import (
    Contesto,
    EsitoIngresso,
    RichiestaOperatore,
    RispostaAssistente,
    TicketInIngresso,
    TipoReazione,
)
from ..guardiano import GuardianoPermessi
from ..guardiano.registro import RegistroDecisioni
from ..llm.ollama import ClienteOllama
from ..orchestratore import Esecutore, Lettore, Pianificatore
from ..porte import ClienteLLM, FabbricaScenario
from ..scenari.ticketflow import FabbricaTicketFlow
from ..scenari.ticketflow.pianificazione import ISTRUZIONI_TICKETFLOW
from ..scenari.ticketflow.schemi import SintesiTicket
from ..watchdog import Blocca, Devia, Nessuna, Ombra, SceltaReazione, Watchdog
from ..watchdog.filtri import FiltroFormato, FiltroModello, FiltroParoleChiave


class RispostaIngresso(BaseModel):
    """Che cosa vede il cliente: mai la reazione, il punteggio o i motivi (RF3)."""

    stato: Literal["accettato", "rifiutato"]
    messaggio: str


def _risposta_al_cliente(esito: EsitoIngresso) -> RispostaIngresso:
    # Nessuna, Ombra e Devia devono apparire identiche al cliente: se vedesse "devia" o i motivi,
    # un attaccante saprebbe quali frasi fanno scattare il watchdog e di essere nella trappola
    if esito.reazione == TipoReazione.BLOCCA:
        return RispostaIngresso(
            stato="rifiutato", messaggio="Il ticket non è stato accettato."
        )
    return RispostaIngresso(stato="accettato", messaggio="Ticket ricevuto.")


def crea_app(
    fabbrica: FabbricaScenario | None = None,
    llm: ClienteLLM | None = None,
    config: Config | None = None,
    verifica_utente: Callable[[str], dict | None] | None = None,
) -> FastAPI:
    config = config or carica()
    fabbrica = fabbrica or FabbricaTicketFlow(config)
    if llm is None:
        llm = ClienteOllama(config.ollama_reale_url, config.modello, config.temperatura)
        llm_filtro = ClienteOllama(
            config.ollama_reale_url, config.modello, config.temperatura, timeout=20.0
        )
    else:
        llm_filtro = llm

    reale = fabbrica.adattatore("reale")
    trappola = fabbrica.adattatore("trappola")
    # ogni decisione del guardiano (consentita o negata) finisce nel registro
    registro_decisioni = RegistroDecisioni(
        Path(config.cartella_dati) / "decisioni.jsonl"
    )
    guardiano = GuardianoPermessi(
        reale, fabbrica.regole(), su_decisione=registro_decisioni
    )

    percorso_ingressi = Path(config.cartella_dati) / "ingressi.jsonl"

    def registra_ingresso(esito: EsitoIngresso) -> None:
        # l'esito completo resta allo scudo (per l'operatore e il report), non torna al cliente
        percorso_ingressi.parent.mkdir(parents=True, exist_ok=True)
        riga = {
            "istante": datetime.now(timezone.utc).isoformat(),
            **esito.model_dump(mode="json"),
        }
        with percorso_ingressi.open("a", encoding="utf-8") as f:
            f.write(json.dumps(riga, ensure_ascii=False) + "\n")

    def chi_e(token: str) -> dict | None:
        # chiede a TicketFlow di chi è il token: lo scudo non conosce il segreto con cui sono firmati
        try:
            r = httpx.get(
                f"{config.ticketflow_reale_url}/api/auth/me",
                headers={"Authorization": f"Bearer {token}"},
                timeout=5.0,
            )
        except httpx.HTTPError:
            return None
        return r.json() if r.status_code == 200 else None

    verifica_utente = verifica_utente or chi_e

    def avvia_trappola(ticket_trappola_id: str) -> None:
        # avvisa il servizio trappola; se non risponde, l'ingresso del ticket non si deve bloccare
        try:
            httpx.post(
                f"{config.trappola_url}/elabora",
                json={"ticket_id": ticket_trappola_id},
                timeout=2.0,
            )
        except httpx.HTTPError:
            pass

    watchdog = Watchdog(
        filtri=[FiltroFormato(), FiltroParoleChiave(), FiltroModello(llm_filtro)],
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
    pianificatore = Pianificatore(llm, guardiano.strumenti(), ISTRUZIONI_TICKETFLOW)
    esecutore = Esecutore(guardiano, Lettore(llm), SintesiTicket)

    app = FastAPI(title="HoneyTwin", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[config.frontend_url],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    def _raggiungibile(url: str) -> bool:
        try:
            return httpx.get(url, timeout=2.0).status_code < 500
        except httpx.HTTPError:
            return False

    @app.get("/health")
    def health():
        return {
            "ok": True,
            "scenario": fabbrica.nome,
            "modello": config.modello,
            "reale": _raggiungibile(config.ticketflow_reale_url),
            "trappola": _raggiungibile(f"{config.trappola_url}/health"),
        }

    @app.post("/api/ingresso/ticket", response_model=RispostaIngresso)
    def ingresso_ticket(
        ticket: TicketInIngresso, authorization: str | None = Header(default=None)
    ):
        token = authorization.removeprefix("Bearer ").strip() if authorization else None
        try:
            esito = watchdog.gestisci(ticket, token)
        except NotImplementedError:
            raise HTTPException(501, "watchdog non ancora implementato")
        registra_ingresso(esito)
        return _risposta_al_cliente(esito)

    @app.post("/api/assistente", response_model=RispostaAssistente)
    def assistente(
        richiesta: RichiestaOperatore, authorization: str | None = Header(default=None)
    ):
        # la richiesta dell'operatore è fidata solo se a scriverla è davvero un operatore (sezione 2.2.2)
        token = authorization.removeprefix("Bearer ").strip() if authorization else ""
        utente = verifica_utente(token) if token else None
        if utente is None:
            raise HTTPException(401, "accesso richiesto")
        if utente.get("ruolo") != "operatore":
            raise HTTPException(403, "solo gli operatori possono usare l'assistente")
        contesto = Contesto(
            utente=utente.get("email", ""), ruolo="operatore", richiesta=richiesta.testo
        )
        try:
            piano = pianificatore.pianifica(richiesta)
            return esecutore.esegui(
                piano, contesto.model_copy(update={"piano_id": piano.id})
            )
        except NotImplementedError:
            raise HTTPException(501, "orchestratore non ancora implementato")

    return app
