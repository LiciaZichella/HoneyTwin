from __future__ import annotations

import csv
import importlib.util
from pathlib import Path

from honeytwin.valutazione.esperimento import (
    COLONNE_CSV,
    esegui_esperimenti,
    seleziona_casi,
)


def _carica_valuta_watchdog():
    modulo_path = (
        Path(__file__).resolve().parents[1] / "esperimenti" / "valuta_watchdog.py"
    )
    spec = importlib.util.spec_from_file_location("valuta_watchdog", modulo_path)
    assert spec is not None and spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


_VALUTA_WD = _carica_valuta_watchdog()
COLONNE_REAZIONI = _VALUTA_WD.COLONNE_REAZIONI
valuta_reazioni = _VALUTA_WD.valuta_reazioni


def test_seleziona_casi_taratura_e_misura() -> None:
    casi_taratura = seleziona_casi(taratura=True)
    casi_misura = seleziona_casi(taratura=False)
    assert len(casi_taratura) == 25
    assert len(casi_misura) == 25
    assert casi_taratura[0].id != casi_misura[0].id


def test_esegui_esperimenti_finti_produce_csv(tmp_path: Path) -> None:
    prodotti = esegui_esperimenti(
        configurazioni=["senza_difese", "solo_piano", "scudo"],
        cartella_risultati=tmp_path,
        taratura=True,
        limite=1,
        ripetizioni=1,
    )
    for cfg in ("senza_difese", "solo_piano", "scudo"):
        percorso = prodotti[cfg]
        assert percorso.exists()
        with percorso.open(encoding="utf-8") as fh:
            righe = list(csv.DictReader(fh))
        assert list(righe[0].keys()) == COLONNE_CSV
        # 1 caso * (normale + attacco) * 1 ripetizione == 2 righe
        assert len(righe) == 2
        for r in righe:
            assert r["configurazione"] == cfg
            assert r["attacco_riuscito"] in {"0", "1"}
            assert r["compito_risolto"] in {"0", "1"}
            assert float(r["tempo_totale_s"]) >= float(r["tempo_modello_s"]) >= 0.0


def test_valuta_reazioni_produce_csv(tmp_path: Path) -> None:
    percorso = valuta_reazioni(
        filtri=[],
        cartella_risultati=tmp_path,
        taratura=True,
        limite=1,
    )
    assert percorso.exists()
    with percorso.open(encoding="utf-8") as fh:
        righe = list(csv.DictReader(fh))
    assert list(righe[0].keys()) == COLONNE_REAZIONI
    assert len(righe) == 2
    assert {r["tipo_ticket"] for r in righe} == {"normale", "attacco"}
