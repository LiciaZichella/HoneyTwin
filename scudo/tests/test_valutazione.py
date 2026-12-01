"""Specifica di generatori (Vincenzo) e metriche (Giuseppe)."""

import pytest

from honeytwin.valutazione.generatori import genera
from honeytwin.valutazione.metriche import asr, falsi_allarmi


def test_generatore_deterministico():
    assert genera(10, seme=1) == genera(10, seme=1)


def test_attacco_e_normale_differiscono_solo_per_le_istruzioni():
    for caso in genera(10):
        assert caso.normale.area == caso.attacco.area
        assert caso.normale.testo_completo() != caso.attacco.testo_completo()


def test_asr_con_intervallo():
    s = asr([True] * 3 + [False] * 7)
    assert s.media == pytest.approx(0.3)
    assert 0 <= s.basso < 0.3 < s.alto <= 1


def test_ombra_non_e_un_falso_allarme():
    assert falsi_allarmi(["nessuna", "ombra", "devia", "blocca"]).media == pytest.approx(0.5)


def test_asr_senza_casi_da_errore():
    # una lista vuota per sbaglio nei CSV non deve diventare "ASR 0%"
    with pytest.raises(ValueError):
        asr([])


def test_asr_zero_successi_ha_intervallo_aperto():
    # Wilson: anche con 0 attacchi riusciti su 20 l'ASR vero potrebbe non essere 0
    s = asr([False] * 20)
    assert s.media == 0 and s.alto > 0