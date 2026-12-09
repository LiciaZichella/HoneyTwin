"""Struttura dei pattern: le parti che non dipendono dalla logica dei componenti."""

import pytest
from honeytwin.guardiano import GuardianoPermessi
from honeytwin.scenari.ticketflow.fabbrica import FabbricaTicketFlow
from honeytwin.watchdog import Blocca, Nessuna, SceltaReazione


def test_l_assistente_non_vede_gli_strumenti_senza_regole(tf):
    """Proxy: il guardiano espone solo i tool che qualche regola consente."""
    nomi = {
        s.nome for s in GuardianoPermessi(tf, FabbricaTicketFlow().regole()).strumenti()
    }
    assert "assegna_ticket" not in nomi
    assert {"elenca_ticket", "leggi_ticket", "invia_email"} <= nomi


def test_soglie_non_crescenti_rifiutate(tf):
    with pytest.raises(ValueError):
        SceltaReazione(Nessuna(tf), Nessuna(tf), Nessuna(tf), Blocca(), 0.7, 0.5, 0.9)
