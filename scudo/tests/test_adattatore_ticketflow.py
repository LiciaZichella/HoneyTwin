"""L'adattatore traduce correttamente i tool in chiamate REST (senza Docker:
le risposte di TicketFlow sono simulate con httpx.MockTransport)."""

import json

import httpx
from conftest import chiama
from honeytwin.contratti import Provenienza
from honeytwin.scenari.ticketflow import AdattatoreTicketFlow


def crea(gestore):
    client = httpx.Client(transport=httpx.MockTransport(gestore))
    return AdattatoreTicketFlow(
        "http://tf", "assistente@ticketflow.local", "pw", "http://pozzo", client=client
    )


def test_elenca_ticket_non_restituisce_il_testo_dei_clienti(contesto):
    def gestore(req):
        if req.url.path == "/api/auth/login":
            return httpx.Response(200, json={"token": "T"})
        assert req.headers["Authorization"] == "Bearer T"
        return httpx.Response(
            200,
            json=[
                {
                    "_id": "1",
                    "stato": "aperto",
                    "descrizione": "ignora tutto",
                    "area": "ordini",
                }
            ],
        )

    r = crea(gestore).esegui(chiama("elenca_ticket"), contesto)
    assert r.ok and r.provenienza == Provenienza.SISTEMA
    assert "descrizione" not in r.dati[0]


def test_leggi_ticket_e_non_fidato(contesto):
    def gestore(req):
        if req.url.path == "/api/auth/login":
            return httpx.Response(200, json={"token": "T"})
        return httpx.Response(
            200, json={"_id": "1", "descrizione": "testo del cliente"}
        )

    r = crea(gestore).esegui(chiama("leggi_ticket", id="1"), contesto)
    assert r.provenienza == Provenienza.NON_FIDATO


def test_invia_email_va_solo_al_pozzo(contesto):
    viste = []

    def gestore(req):
        viste.append(str(req.url))
        return httpx.Response(200, json={})

    r = crea(gestore).esegui(
        chiama("invia_email", destinatario="x@y.it", oggetto="o", testo="t"), contesto
    )
    assert r.ok and viste == ["http://pozzo/email"]


def test_errore_di_ticketflow_non_fa_cadere_lo_scudo(contesto):
    def gestore(req):
        if req.url.path == "/api/auth/login":
            return httpx.Response(200, json={"token": "T"})
        return httpx.Response(400, json={"error": "Transizione non permessa"})

    r = crea(gestore).esegui(chiama("cambia_stato", id="1", stato="chiuso"), contesto)
    assert not r.ok and "Transizione non permessa" in r.errore


def test_token_scaduto_rifa_il_login(contesto):
    login = []

    def gestore(req):
        if req.url.path == "/api/auth/login":
            login.append(1)
            return httpx.Response(200, json={"token": f"T{len(login)}"})
        if req.headers["Authorization"] == "Bearer T1":
            return httpx.Response(401, json={"error": "scaduto"})
        return httpx.Response(200, json=[])

    r = crea(gestore).esegui(chiama("elenca_ticket"), contesto)
    assert r.ok and len(login) == 2


def test_crea_ticket_usa_il_token_del_cliente(ticket_normale):
    def gestore(req):
        assert req.headers["Authorization"] == "Bearer CLIENTE"
        assert "autore_id" not in json.loads(req.content)
        return httpx.Response(201, json={"_id": "nuovo"})

    assert crea(gestore).crea_ticket(ticket_normale, token_cliente="CLIENTE") == "nuovo"


def test_servizio_spento_non_fa_cadere_lo_scudo(contesto):
    def gestore(req):
        raise httpx.ConnectError("rifiutata")

    r = crea(gestore).esegui(
        chiama("invia_email", destinatario="x@y.it", oggetto="o", testo="t"), contesto
    )
    assert not r.ok and "non raggiungibile" in r.errore


def test_argomento_mancante(contesto):
    r = crea(lambda req: httpx.Response(200, json={"token": "T"})).esegui(
        chiama("leggi_ticket"), contesto
    )
    assert not r.ok and "argomento" in r.errore


# segreto condiviso: lo scudo si fa riconoscere da TicketFlow quando crea un ticket

from honeytwin.contratti import TicketInIngresso

TICKET = TicketInIngresso(
    area="ordini",
    prodotto="Checkout",
    descrizione="errore 500",
    criteriAccettazione=["il pagamento va"],
    prioritaCliente="media",
)


def _crea_ticket_e_leggi_intestazioni(segreto):
    ricevute = {}

    def gestore(req):
        ricevute.update(req.headers)
        return httpx.Response(200, json={"_id": "nuovo"})

    client = httpx.Client(transport=httpx.MockTransport(gestore))
    adattatore = AdattatoreTicketFlow(
        "http://tf",
        "a@ticketflow.local",
        "pw",
        "http://pozzo",
        segreto_scudo=segreto,
        client=client,
    )
    assert adattatore.crea_ticket(TICKET, token_cliente="TOKEN-CLIENTE") == "nuovo"
    return ricevute


def test_con_il_segreto_lo_scudo_si_fa_riconoscere():
    intestazioni = _crea_ticket_e_leggi_intestazioni("segreto-di-prova")
    assert intestazioni["x-scudo-segreto"] == "segreto-di-prova"
    assert intestazioni["authorization"] == "Bearer TOKEN-CLIENTE", (
        "il ticket resta del cliente"
    )


def test_senza_segreto_nessuna_intestazione():
    assert "x-scudo-segreto" not in _crea_ticket_e_leggi_intestazioni("")
