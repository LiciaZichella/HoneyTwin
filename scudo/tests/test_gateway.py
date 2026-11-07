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
