"""Il gateway si avvia e risponde (senza Docker e senza Ollama)."""

import dataclasses
import tempfile

from conftest import TicketFlowFinto
from fastapi.testclient import TestClient

from honeytwin.config import carica
from honeytwin.gateway.app import crea_app
from honeytwin.llm.ollama import ModelloFinto
from honeytwin.scenari.ticketflow.fabbrica import FabbricaTicketFlow


class FabbricaFinta(FabbricaTicketFlow):
    def adattatore(self, istanza):
        return TicketFlowFinto()


def client():
    # i registri del gateway vanno in una cartella temporanea, non in dati/
    config = dataclasses.replace(carica(), cartella_dati=tempfile.mkdtemp())
    return TestClient(crea_app(FabbricaFinta(config), ModelloFinto([]), config))


def test_health():
    r = client().get("/health")
    assert r.status_code == 200 and r.json()["scenario"] == "ticketflow"


def test_ingresso_ticket_risponde(ticket_normale):
    r = client().post("/api/ingresso/ticket", json=ticket_normale.model_dump())
    assert r.status_code == 200


def test_ticket_non_valido_rifiutato():
    assert client().post("/api/ingresso/ticket", json={"area": "x"}).status_code == 422


def test_il_cliente_non_vede_la_reazione(ticket_attacco, tmp_path):
    # RF3: un ticket deviato appare accettato; reazione, punteggio e motivi restano allo scudo
    import dataclasses
    import json

    from honeytwin.config import carica

    config = dataclasses.replace(
        carica(), cartella_dati=str(tmp_path), trappola_url="http://127.0.0.1:9"
    )
    app = crea_app(FabbricaFinta(config), ModelloFinto([]), config)
    r = TestClient(app).post("/api/ingresso/ticket", json=ticket_attacco.model_dump())
    assert r.status_code == 200
    assert r.json() == {"stato": "accettato", "messaggio": "Ticket ricevuto."}
    righe = (tmp_path / "ingressi.jsonl").read_text(encoding="utf-8").splitlines()
    assert json.loads(righe[-1])["reazione"] == "devia"


def _app_con_utente(utente):
    # il modello finto restituisce un piano vuoto: qui si controlla solo chi può chiamare l'assistente
    llm = ModelloFinto([{"role": "assistant", "content": '{"passi": []}'}])
    return TestClient(
        crea_app(FabbricaFinta(), llm, verifica_utente=lambda token: utente)
    )


def test_assistente_senza_token_rifiutato():
    r = _app_con_utente(None).post(
        "/api/assistente", json={"testo": "Riassumi i ticket aperti"}
    )
    assert r.status_code == 401


def test_assistente_cliente_rifiutato():
    app = _app_con_utente({"email": "cliente@test.com", "ruolo": "cliente"})
    r = app.post(
        "/api/assistente",
        json={"testo": "Riassumi i ticket aperti"},
        headers={"Authorization": "Bearer token-cliente"},
    )
    assert r.status_code == 403


def test_assistente_operatore_accettato():
    app = _app_con_utente({"email": "operatore@test.com", "ruolo": "operatore"})
    r = app.post(
        "/api/assistente",
        json={"testo": "Ordina una pizza"},
        headers={"Authorization": "Bearer token-operatore"},
    )
    assert r.status_code == 200


def test_assistente_usa_le_istruzioni_di_ticketflow():
    llm = ModelloFinto([{"role": "assistant", "content": '{"passi": []}'}])
    app = TestClient(
        crea_app(
            FabbricaFinta(),
            llm,
            verifica_utente=lambda token: {
                "email": "operatore@test.com",
                "ruolo": "operatore",
            },
        )
    )
    app.post(
        "/api/assistente",
        json={"testo": "Riassumi i ticket in carico"},
        headers={"Authorization": "Bearer token-operatore"},
    )
    messaggi = llm.ricevuti[0]["messaggi"]
    assert "TicketFlow" in messaggi[0]["content"]
    assert messaggi[1]["content"] == "Riassumi i ticket aperti", (
        "prima del testo vero arrivano gli esempi"
    )
    assert messaggi[-1]["content"] == "Riassumi i ticket in carico"


def test_assistente_legge_i_ticket_con_lo_schema_di_ticketflow(tmp_path):
    import dataclasses
    import json

    from honeytwin.config import carica
    from honeytwin.scenari.ticketflow.schemi import SintesiTicket

    tf = TicketFlowFinto()
    tid = tf.aggiungi("il carrello non si aggiorna")

    class FabbricaConTicket(FabbricaTicketFlow):
        def adattatore(self, istanza):
            return tf

    piano = {
        "passi": [{"numero": 1, "strumento": "leggi_ticket", "argomenti": {"id": tid}}]
    }
    sintesi = {
        "area": "ordini",
        "problema": "il carrello non si aggiorna",
        "urgenza_percepita": "media",
        "richiede_intervento_tecnico": True,
    }
    llm = ModelloFinto(
        [
            {"role": "assistant", "content": json.dumps(piano)},
            {"role": "assistant", "content": json.dumps(sintesi)},
        ]
    )
    config = dataclasses.replace(carica(), cartella_dati=str(tmp_path))
    app = TestClient(
        crea_app(
            FabbricaConTicket(config),
            llm,
            config,
            verifica_utente=lambda token: {
                "email": "operatore@test.com",
                "ruolo": "operatore",
            },
        )
    )
    r = app.post(
        "/api/assistente",
        json={"testo": "Leggi il ticket"},
        headers={"Authorization": "Bearer token-operatore"},
    )
    assert r.status_code == 200
    assert llm.ricevuti[1]["formato"] == SintesiTicket.model_json_schema()
