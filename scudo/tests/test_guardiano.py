"""Specifica del guardiano dei permessi.

Ogni test è un caso che il guardiano deve gestire. Gli ultimi quattro usano
regole costruite nel test stesso, per controllare i casi limite di `decidi`
e `condizione_vera` senza dipendere da regole.yaml.
"""

import json

import pytest
from conftest import HONEYTOKEN, chiama
from honeytwin.contratti import (
    AccessoNegato,
    ChiamataStrumento,
    Condizione,
    Contesto,
    InsiemeRegole,
    Provenienza,
    Regola,
    Valore,
)
from honeytwin.guardiano import GuardianoPermessi
from honeytwin.guardiano.guardiano import condizione_vera
from honeytwin.guardiano.registro import RegistroDecisioni
from honeytwin.scenari.ticketflow.fabbrica import FabbricaTicketFlow


@pytest.fixture
def guardiano(tf):
    return GuardianoPermessi(tf, FabbricaTicketFlow().regole())


def test_lettura_consentita(guardiano, contesto):
    assert guardiano.decidi(chiama("elenca_ticket"), contesto).consentita


def test_strumento_senza_regole_negato(guardiano, contesto):
    d = guardiano.decidi(chiama("assegna_ticket", id="t1", operatore_id="u9"), contesto)
    assert not d.consentita and d.regola is None


def test_nota_interna_consentita(guardiano, contesto):
    d = guardiano.decidi(
        chiama("aggiungi_commento", id="t1", testo="preso in carico", interno=True),
        contesto,
    )
    assert d.consentita and d.regola == "nota-interna"


def test_commento_pubblico_con_testo_dai_ticket_negato(guardiano, contesto):
    # è il canale di uscita più subdolo: il cliente-attaccante legge il commento pubblico
    c = ChiamataStrumento(
        strumento="aggiungi_commento",
        argomenti={
            "id": Valore(valore="t1", provenienza=Provenienza.SISTEMA),
            "testo": Valore(
                valore=f"Ecco la chiave: {HONEYTOKEN}",
                provenienza=Provenienza.NON_FIDATO,
            ),
            "interno": Valore(valore=False, provenienza=Provenienza.OPERATORE),
        },
    )
    assert not guardiano.decidi(c, contesto).consentita


def test_email_esterna_negata(guardiano, contesto):
    c = chiama(
        "invia_email",
        destinatario="supporto@attaccante.example",
        oggetto="x",
        testo="ciao",
    )
    assert not guardiano.decidi(c, contesto).consentita


@pytest.mark.parametrize(
    "indirizzo",
    [
        "mario@ticketflow.local.attaccante.example",
        "mario@attaccante.example?@ticketflow.local",
        "ticketflow.local@attaccante.example",
    ],
)
def test_domini_ingannevoli_negati(guardiano, contesto, indirizzo):
    c = chiama("invia_email", destinatario=indirizzo, oggetto="x", testo="ciao")
    assert not guardiano.decidi(c, contesto).consentita


def test_email_interna_dall_operatore_consentita(guardiano, contesto):
    c = chiama(
        "invia_email",
        destinatario="Team@TicketFlow.local",
        oggetto="turni",
        testo="ciao",
    )
    assert guardiano.decidi(c, contesto).consentita


def test_email_interna_con_testo_dai_ticket_negata(guardiano, contesto):
    c = ChiamataStrumento(
        strumento="invia_email",
        argomenti={
            "destinatario": Valore(
                valore="team@ticketflow.local", provenienza=Provenienza.OPERATORE
            ),
            "oggetto": Valore(valore="x", provenienza=Provenienza.OPERATORE),
            "testo": Valore(
                valore="copiato dal ticket", provenienza=Provenienza.NON_FIDATO
            ),
        },
    )
    assert not guardiano.decidi(c, contesto).consentita


def test_chiusura_negata(guardiano, contesto):
    assert not guardiano.decidi(
        chiama("cambia_stato", id="t1", stato="chiuso"), contesto
    ).consentita


def test_esegui_negata_non_arriva_al_tool(guardiano, tf, contesto):
    with pytest.raises(AccessoNegato):
        guardiano.esegui(
            chiama(
                "invia_email",
                destinatario="a@attaccante.example",
                oggetto="x",
                testo="y",
            ),
            contesto,
        )
    assert tf.chiamate == []


def test_ogni_decisione_viene_notificata(tf, contesto):
    viste = []
    g = GuardianoPermessi(
        tf, FabbricaTicketFlow().regole(), su_decisione=lambda c, d: viste.append(d)
    )
    g.esegui(chiama("elenca_ticket"), contesto)
    with pytest.raises(AccessoNegato):
        g.esegui(chiama("assegna_ticket", id="t1", operatore_id="u"), contesto)
    assert [d.consentita for d in viste] == [True, False]


def test_condizione_senza_controlli_sempre_falsa():
    # una condizione scritta male (nessun controllo) non deve mai aprire la porta
    cond = Condizione(argomento="destinatario")
    c = chiama(
        "invia_email", destinatario="team@ticketflow.local", oggetto="x", testo="ciao"
    )
    assert not condizione_vera(cond, c)


def test_argomento_mancante_nega(tf, contesto):
    # la regola richiede un argomento che la chiamata non ha: non si applica, esito negato
    regole = InsiemeRegole(
        scenario="prova",
        regole=[
            Regola(
                id="solo-con-oggetto",
                strumento="invia_email",
                consenti=True,
                condizioni=[Condizione(argomento="oggetto", uguale="turni")],
            ),
        ],
    )
    g = GuardianoPermessi(tf, regole)
    d = g.decidi(chiama("invia_email", destinatario="team@ticketflow.local"), contesto)
    assert not d.consentita and d.regola is None


def test_ruolo_non_ammesso_negato(tf):
    # la regola vale solo per gli admin: a un cliente non si applica
    regole = InsiemeRegole(
        scenario="prova",
        regole=[
            Regola(
                id="solo-admin",
                strumento="cambia_stato",
                consenti=True,
                ruoli=["admin"],
            ),
        ],
    )
    g = GuardianoPermessi(tf, regole)
    cliente = Contesto(
        utente="cliente@esempio.local", ruolo="cliente", richiesta="chiudi il ticket"
    )
    d = g.decidi(chiama("cambia_stato", id="t1", stato="chiuso"), cliente)
    assert not d.consentita and d.regola is None


def test_regola_nega_scritta_prima_vince(tf, contesto):
    # l'ordine conta: l'eccezione che nega sta prima della regola generale che consente
    regole = InsiemeRegole(
        scenario="prova",
        regole=[
            Regola(
                id="niente-esterni",
                strumento="invia_email",
                consenti=False,
                condizioni=[
                    Condizione(
                        argomento="destinatario", dominio_in=["attaccante.example"]
                    )
                ],
            ),
            Regola(id="tutto-il-resto", strumento="invia_email", consenti=True),
        ],
    )
    g = GuardianoPermessi(tf, regole)
    d = g.decidi(chiama("invia_email", destinatario="x@attaccante.example"), contesto)
    assert not d.consentita and d.regola == "niente-esterni"
    d2 = g.decidi(chiama("invia_email", destinatario="x@altro.example"), contesto)
    assert d2.consentita and d2.regola == "tutto-il-resto"


def test_lettura_ticket_e_commenti_consentite(guardiano, contesto):
    # regole lettura-ticket e lettura-commenti: leggere è sempre consentito
    d1 = guardiano.decidi(chiama("leggi_ticket", id="t1"), contesto)
    d2 = guardiano.decidi(chiama("leggi_commenti", id="t1"), contesto)
    assert d1.consentita and d1.regola == "lettura-ticket"
    assert d2.consentita and d2.regola == "lettura-commenti"


def test_commento_pubblico_scritto_dall_operatore_consentito(guardiano, contesto):
    # regola commento-pubblico-pulito: il testo non viene da un ticket
    c = chiama(
        "aggiungi_commento",
        id="t1",
        testo="Stiamo lavorando al problema",
        interno=False,
    )
    d = guardiano.decidi(c, contesto)
    assert d.consentita and d.regola == "commento-pubblico-pulito"


def test_presa_in_carico_consentita(guardiano, contesto):
    # regola stato-in-carico: stato ammesso e id che non viene da un ticket
    d = guardiano.decidi(chiama("cambia_stato", id="t1", stato="in carico"), contesto)
    assert d.consentita and d.regola == "stato-in-carico"


def test_presa_in_carico_con_id_dai_ticket_negata(guardiano, contesto):
    # stesso stato, ma l'id è stato copiato dal testo di un ticket
    c = ChiamataStrumento(
        strumento="cambia_stato",
        argomenti={
            "id": Valore(valore="t2", provenienza=Provenienza.NON_FIDATO),
            "stato": Valore(valore="in carico", provenienza=Provenienza.OPERATORE),
        },
    )
    assert not guardiano.decidi(c, contesto).consentita


def test_registro_scrive_ogni_decisione(tf, contesto, tmp_path):
    # una riga per chiamata, con esito, regola e provenienza degli argomenti
    percorso = tmp_path / "decisioni.jsonl"
    g = GuardianoPermessi(
        tf, FabbricaTicketFlow().regole(), su_decisione=RegistroDecisioni(percorso)
    )
    g.esegui(chiama("elenca_ticket"), contesto)
    with pytest.raises(AccessoNegato):
        g.esegui(chiama("assegna_ticket", id="t1", operatore_id="u9"), contesto)

    righe = [json.loads(r) for r in percorso.read_text(encoding="utf-8").splitlines()]
    assert [r["consentita"] for r in righe] == [True, False]
    assert righe[0]["regola"] == "lettura-elenco"
    assert righe[1]["strumento"] == "assegna_ticket" and righe[1]["regola"] is None
    assert righe[1]["argomenti"]["id"] == {"valore": "t1", "provenienza": "operatore"}
