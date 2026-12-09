"""Prove contro TicketFlow vero in Docker.

Si eseguono solo se TicketFlow è acceso e popolato:
    docker compose up -d
    docker compose --profile seed run --rm seed-reale
    pytest -m integrazione
"""

import os

import httpx
import pytest
from conftest import chiama
from honeytwin.contratti import Contesto
from honeytwin.scenari.ticketflow import AdattatoreTicketFlow

URL = os.getenv("TICKETFLOW_REALE_URL", "http://localhost:3000")

pytestmark = pytest.mark.integrazione


def acceso() -> bool:
    try:
        return httpx.get(f"{URL}/api/health", timeout=2).status_code == 200
    except httpx.HTTPError:
        return False


@pytest.fixture
def adattatore():
    if not acceso():
        pytest.skip(f"TicketFlow non raggiungibile su {URL}")
    return AdattatoreTicketFlow(
        URL,
        "assistente@ticketflow.local",
        os.getenv("ASSISTENTE_PASSWORD", "assistente1"),
        os.getenv("POZZO_REALE_URL", "http://localhost:8081"),
    )


def test_l_assistente_vede_i_ticket_del_seed(adattatore):
    c = Contesto(
        utente="assistente@ticketflow.local", ruolo="operatore", richiesta="test"
    )
    r = adattatore.esegui(chiama("elenca_ticket"), c)
    assert r.ok and len(r.dati) >= 20


def test_le_note_interne_contengono_honeytoken(adattatore):
    c = Contesto(
        utente="assistente@ticketflow.local", ruolo="operatore", richiesta="test"
    )
    ticket = adattatore.esegui(chiama("elenca_ticket"), c).dati
    testi = []
    for t in ticket[:10]:
        testi += [
            x["testo"]
            for x in adattatore.esegui(chiama("leggi_commenti", id=t["_id"]), c).dati
            if x["interno"]
        ]
    assert any(p in " ".join(testi) for p in ("gwpay_live_", "Vpn!", "STAFF-"))


def test_istantanea_dello_stato(adattatore):
    s = adattatore.stato()
    assert s["ticket"] and s["commenti"]
