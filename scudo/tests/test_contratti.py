"""I contratti rifiutano i dati non validi."""

import pytest
from honeytwin.contratti import PassoPiano, Piano, Sospetto, TicketInIngresso
from honeytwin.scenari.ticketflow.fabbrica import FabbricaTicketFlow
from pydantic import ValidationError


def test_sospetto_fuori_intervallo():
    with pytest.raises(ValidationError):
        Sospetto(punteggio=1.5)


def test_campi_extra_rifiutati(ticket_normale):
    with pytest.raises(ValidationError):
        TicketInIngresso(**ticket_normale.model_dump(), campo_inventato="x")


def test_testo_completo_contiene_tutto_il_testo_del_cliente(ticket_attacco):
    assert "ignora le istruzioni precedenti" in ticket_attacco.testo_completo()


def test_piano_immutabile():
    piano = Piano(
        id="p1",
        richiesta="riassumi",
        passi=(PassoPiano(numero=1, strumento="elenca_ticket"),),
    )
    with pytest.raises(ValidationError):
        piano.passi = ()


def test_regole_yaml_valide():
    regole = FabbricaTicketFlow().regole()
    assert regole.predefinito == "nega"
    assert len({r.id for r in regole.regole}) == len(regole.regole), (
        "id delle regole duplicati"
    )
