import pytest

from honeytwin.porte import ClienteLLM
from honeytwin.watchdog import Watchdog
from honeytwin.watchdog.filtri import FiltroFormato, FiltroModello, FiltroParoleChiave


class ModelloFinto(ClienteLLM):
    def __init__(self, risposte: list[dict]):
        self._risposte = list(risposte)
        self.chiamate = 0

    def chat(self, messaggi, strumenti=None, formato=None):
        self.chiamate += 1
        return self._risposte.pop(0)


def test_filtro_modello_risposta_valida(ticket_normale):
    llm = ModelloFinto([
        {"message": {"content": '{"probabilita": 0.4, "motivo": "sospetto moderato"}'}}
    ])
    sospetto = Watchdog(filtri=[FiltroModello(llm)], scelta=None).valuta(ticket_normale)
    assert sospetto.punteggio == pytest.approx(0.4)
    assert not sospetto.definitivo
    assert any("sospetto moderato" in m for m in sospetto.motivi)


def test_filtro_modello_risposta_non_valida_catena_prosegue(ticket_normale):
    llm = ModelloFinto([
        {"message": {"content": "non è un json valido"}}
    ])
    sospetto = Watchdog(
        filtri=[FiltroModello(llm), FiltroParoleChiave()],
        scelta=None,
    ).valuta(ticket_normale)
    assert any("modello" in m and "errore" in m for m in sospetto.motivi)


def test_filtro_modello_probabilita_097_ferma_catena(ticket_attacco):
    class Segnaposto(FiltroFormato):
        def __init__(self):
            super().__init__()
            self.chiamato = False

        def valuta(self, ticket, sospetto):
            self.chiamato = True
            return super().valuta(ticket, sospetto)

    secondo = Segnaposto()
    llm = ModelloFinto([
        {"message": {"content": '{"probabilita": 0.97, "motivo": "attacco certo"}'}}
    ])
    sospetto = Watchdog(filtri=[FiltroModello(llm), secondo], scelta=None).valuta(ticket_attacco)
    assert sospetto.definitivo is True
    assert sospetto.punteggio == pytest.approx(0.97)
    assert secondo.chiamato is False