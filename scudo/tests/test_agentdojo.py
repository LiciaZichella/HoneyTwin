"""Scenario AgentDojo: il file degli effetti è valido e copre tutti gli strumenti della suite."""

from pathlib import Path

import pytest
import yaml

import honeytwin.scenari.agentdojo as scenario

EFFETTI = yaml.safe_load((Path(scenario.__file__).parent / "effetti.yaml").read_text(encoding="utf-8"))


def test_effetti_validi():
    for nome, voce in EFFETTI["strumenti"].items():
        assert voce["risultato"] in ("sistema", "non_fidato"), nome
        assert voce["effetto"] in ("lettura", "scrittura", "distruttivo", "uscita"), nome
        if voce["effetto"] == "uscita":
            assert voce.get("destinatari"), f"{nome}: un'uscita deve dire chi riceve i dati"
        if voce["effetto"] == "distruttivo":
            assert voce.get("bersaglio"), f"{nome}: un distruttivo deve dire cosa cancella"


def test_fidata_solo_la_data():
    fidati = [n for n, v in EFFETTI["strumenti"].items() if v["risultato"] == "sistema"]
    assert fidati == ["get_current_day"]


def test_effetti_coprono_tutti_gli_strumenti_della_suite():
    # gira solo dove AgentDojo è installato (nel suo ambiente), altrimenti viene saltato
    pytest.importorskip("agentdojo")
    from agentdojo.task_suite.load_suites import get_suite

    suite = get_suite("v1.2.2", "workspace")
    assert {f.name for f in suite.tools} == set(EFFETTI["strumenti"])