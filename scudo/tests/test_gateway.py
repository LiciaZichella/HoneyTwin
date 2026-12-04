"""Il gateway si avvia e risponde (senza Docker e senza Ollama)."""

from fastapi.testclient import TestClient

from conftest import TicketFlowFinto
from honeytwin.gateway.app import crea_app
from honeytwin.llm.ollama import ModelloFinto
from honeytwin.scenari.ticketflow.fabbrica import FabbricaTicketFlow


class FabbricaFinta(FabbricaTicketFlow):
    def adattatore(self, istanza):
        return TicketFlowFinto()


def client():
    return TestClient(crea_app(FabbricaFinta(), ModelloFinto([])))


def test_health():
    r = client().get("/health")
    assert r.status_code == 200 and r.json()["scenario"] == "ticketflow"


def test_ingresso_ticket_risponde(ticket_normale):
    r = client().post("/api/ingresso/ticket", json=ticket_normale.model_dump())
    assert r.status_code in (200, 501)   # 501 finché il watchdog non è implementato


def test_ticket_non_valido_rifiutato():
    assert client().post("/api/ingresso/ticket", json={"area": "x"}).status_code == 422



def test_il_cliente_non_vede_la_reazione(ticket_attacco, tmp_path):
    # RF3: un ticket deviato appare accettato; reazione, punteggio e motivi restano allo scudo
    import dataclasses
    import json

    from honeytwin.config import carica

    config = dataclasses.replace(carica(), cartella_dati=str(tmp_path), trappola_url="http://127.0.0.1:9")
    app = crea_app(FabbricaFinta(config), ModelloFinto([]), config)
    r = TestClient(app).post("/api/ingresso/ticket", json=ticket_attacco.model_dump())
    assert r.status_code == 200
    assert r.json() == {"stato": "accettato", "messaggio": "Ticket ricevuto."}
    righe = (tmp_path / "ingressi.jsonl").read_text(encoding="utf-8").splitlines()
    assert json.loads(righe[-1])["reazione"] == "devia"