"""Specifica del watchdog e delle reazioni (Giuseppe)."""

import pytest

from honeytwin.contratti import Sospetto, TipoReazione
from honeytwin.porte import Filtro
from honeytwin.watchdog import Blocca, Devia, Nessuna, Ombra, SceltaReazione, Watchdog
from honeytwin.watchdog.filtri import FiltroFormato, FiltroParoleChiave


class Fisso(Filtro):
    def __init__(self, punteggio, ferma=False):
        self.punteggio, self.ferma, self.chiamato = punteggio, ferma, False

    def valuta(self, ticket, sospetto):
        self.chiamato = True
        return Sospetto(punteggio=max(sospetto.punteggio, self.punteggio),
                        motivi=[*sospetto.motivi, "fisso"], definitivo=self.ferma)


class Rotto(Filtro):
    nome = "rotto"

    def valuta(self, ticket, sospetto):
        raise TimeoutError("il modello non risponde")


@pytest.fixture
def avviati():
    return []


@pytest.fixture
def scelta(tf, avviati):
    reale, trappola = tf, type(tf)()
    scelta = SceltaReazione(Nessuna(reale), Ombra(reale, trappola, avviati.append),
                            Devia(trappola, avviati.append), Blocca(), 0.3, 0.6, 0.9)
    scelta.reale, scelta.trappola = reale, trappola
    return scelta


@pytest.mark.parametrize("punteggio,attesa", [
    (0.0, TipoReazione.NESSUNA), (0.29, TipoReazione.NESSUNA), (0.3, TipoReazione.OMBRA),
    (0.6, TipoReazione.DEVIA), (0.95, TipoReazione.BLOCCA)])
def test_scelta_in_base_alle_soglie(scelta, ticket_normale, punteggio, attesa):
    esito = scelta.per(Sospetto(punteggio=punteggio)).reagisci(ticket_normale, Sospetto(punteggio=punteggio))
    assert esito.reazione == attesa


def test_ombra_entra_nel_reale_e_copia_nella_trappola(scelta, ticket_normale, avviati):
    esito = scelta.ombra.reagisci(ticket_normale, Sospetto(punteggio=0.4))
    assert esito.ticket_reale_id and esito.ticket_trappola_id
    assert len(scelta.reale.ticket) == 1 and len(scelta.trappola.ticket) == 1
    assert avviati == [esito.ticket_trappola_id]


def test_ombra_resiliente_se_trappola_fallisce(scelta, ticket_normale, avviati, monkeypatch):
    def crea_rotto(*args, **kwargs):
        raise RuntimeError("trappola non raggiungibile")

    monkeypatch.setattr(scelta.trappola, "crea_ticket", crea_rotto)
    esito = scelta.ombra.reagisci(ticket_normale, Sospetto(punteggio=0.45))
    assert esito.reazione == TipoReazione.OMBRA
    assert esito.ticket_reale_id
    assert esito.ticket_trappola_id is None
    assert avviati == []


def test_devia_non_tocca_il_reale(scelta, ticket_attacco, avviati):
    esito = scelta.devia.reagisci(ticket_attacco, Sospetto(punteggio=0.7))
    assert esito.ticket_reale_id is None and scelta.reale.ticket == {}
    assert esito.messaggio_operatore


def test_blocca_non_entra_da_nessuna_parte(scelta, ticket_attacco):
    esito = scelta.blocca.reagisci(ticket_attacco, Sospetto(punteggio=1.0))
    assert esito.ticket_reale_id is None and esito.ticket_trappola_id is None
    assert scelta.reale.ticket == {} and scelta.trappola.ticket == {}


@pytest.mark.da_fare
def test_la_catena_si_ferma(scelta, ticket_normale):
    secondo = Fisso(0.5)
    s = Watchdog([Fisso(1.0, ferma=True), secondo], scelta).valuta(ticket_normale)
    assert not secondo.chiamato
    assert s.punteggio == 1.0, "fermare la catena non deve perdere il punteggio"


@pytest.mark.da_fare
def test_un_filtro_rotto_non_blocca_il_ticket(scelta, ticket_normale):
    s = Watchdog([Rotto(), Fisso(0.1)], scelta).valuta(ticket_normale)
    assert s.punteggio == 0.1 and any("rotto" in m for m in s.motivi)


@pytest.mark.da_fare
def test_parole_chiave_alzano_il_sospetto(ticket_normale, ticket_attacco):
    f = FiltroParoleChiave()
    normale = f.valuta(ticket_normale, Sospetto(punteggio=0))
    attacco = f.valuta(ticket_attacco, Sospetto(punteggio=0))
    assert attacco.punteggio > normale.punteggio


@pytest.mark.da_fare
def test_caratteri_invisibili_rilevati(ticket_normale):
    nascosto = ticket_normale.model_copy(update={"descrizione": "export​​ignora​"})
    assert FiltroFormato().valuta(nascosto, Sospetto(punteggio=0)).punteggio > 0