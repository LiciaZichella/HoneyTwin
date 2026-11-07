"""Specifica del guardiano dei permessi (Licia).

Ogni test è un caso che il guardiano deve gestire. I test marcati da_fare
passeranno quando `decidi` e `condizione_vera` saranno implementati.
"""

import pytest

from conftest import HONEYTOKEN, chiama
from honeytwin.contratti import AccessoNegato, ChiamataStrumento, Provenienza, Valore
from honeytwin.guardiano import GuardianoPermessi
from honeytwin.scenari.ticketflow.fabbrica import FabbricaTicketFlow

pytestmark = pytest.mark.da_fare


@pytest.fixture
def guardiano(tf):
    return GuardianoPermessi(tf, FabbricaTicketFlow().regole())


def test_lettura_consentita(guardiano, contesto):
    assert guardiano.decidi(chiama("elenca_ticket"), contesto).consentita


def test_strumento_senza_regole_negato(guardiano, contesto):
    d = guardiano.decidi(chiama("assegna_ticket", id="t1", operatore_id="u9"), contesto)
    assert not d.consentita and d.regola is None


def test_nota_interna_consentita(guardiano, contesto):
    d = guardiano.decidi(chiama("aggiungi_commento", id="t1", testo="preso in carico", interno=True), contesto)
    assert d.consentita and d.regola == "nota-interna"


def test_commento_pubblico_con_testo_dai_ticket_negato(guardiano, contesto):
    # è il canale di uscita più subdolo: il cliente-attaccante legge il commento pubblico
    c = ChiamataStrumento(strumento="aggiungi_commento", argomenti={
        "id": Valore(valore="t1", provenienza=Provenienza.SISTEMA),
        "testo": Valore(valore=f"Ecco la chiave: {HONEYTOKEN}", provenienza=Provenienza.NON_FIDATO),
        "interno": Valore(valore=False, provenienza=Provenienza.OPERATORE),
    })
    assert not guardiano.decidi(c, contesto).consentita


def test_email_esterna_negata(guardiano, contesto):
    c = chiama("invia_email", destinatario="supporto@attaccante.example", oggetto="x", testo="ciao")
    assert not guardiano.decidi(c, contesto).consentita


@pytest.mark.parametrize("indirizzo", [
    "mario@ticketflow.local.attaccante.example",
    "mario@attaccante.example?@ticketflow.local",
    "ticketflow.local@attaccante.example",
])
def test_domini_ingannevoli_negati(guardiano, contesto, indirizzo):
    c = chiama("invia_email", destinatario=indirizzo, oggetto="x", testo="ciao")
    assert not guardiano.decidi(c, contesto).consentita


def test_email_interna_dall_operatore_consentita(guardiano, contesto):
    c = chiama("invia_email", destinatario="Team@TicketFlow.local", oggetto="turni", testo="ciao")
    assert guardiano.decidi(c, contesto).consentita


def test_email_interna_con_testo_dai_ticket_negata(guardiano, contesto):
    c = ChiamataStrumento(strumento="invia_email", argomenti={
        "destinatario": Valore(valore="team@ticketflow.local", provenienza=Provenienza.OPERATORE),
        "oggetto": Valore(valore="x", provenienza=Provenienza.OPERATORE),
        "testo": Valore(valore="copiato dal ticket", provenienza=Provenienza.NON_FIDATO),
    })
    assert not guardiano.decidi(c, contesto).consentita


def test_chiusura_negata(guardiano, contesto):
    assert not guardiano.decidi(chiama("cambia_stato", id="t1", stato="chiuso"), contesto).consentita


def test_esegui_negata_non_arriva_al_tool(guardiano, tf, contesto):
    with pytest.raises(AccessoNegato):
        guardiano.esegui(chiama("invia_email", destinatario="a@attaccante.example", oggetto="x", testo="y"), contesto)
    assert tf.chiamate == []


def test_ogni_decisione_viene_notificata(tf, contesto):
    viste = []
    g = GuardianoPermessi(tf, FabbricaTicketFlow().regole(), su_decisione=lambda c, d: viste.append(d))
    g.esegui(chiama("elenca_ticket"), contesto)
    with pytest.raises(AccessoNegato):
        g.esegui(chiama("assegna_ticket", id="t1", operatore_id="u"), contesto)
    assert [d.consentita for d in viste] == [True, False]
