"""Vincoli architetturali verificati in automatico.

Microkernel: il nucleo (contratti, porte) e i componenti dello scudo non devono
dipendere da uno scenario specifico. Solo gateway e scenari/ possono importare
TicketFlow. È il modo in cui misuriamo l'estendibilità: aggiungere AgentDojo
non deve richiedere modifiche ai componenti.
"""

import ast
from pathlib import Path

import pytest

SRC = Path(__file__).parents[1] / "src" / "honeytwin"
INDIPENDENTI = [
    "contratti.py",
    "porte.py",
    "guardiano",
    "orchestratore",
    "watchdog",
    "trappola",
    "valutazione",
]


def importazioni(percorso: Path) -> set[str]:
    albero = ast.parse(percorso.read_text(encoding="utf-8"))
    nomi = set()
    for nodo in ast.walk(albero):
        if isinstance(nodo, ast.ImportFrom):
            nomi.add(("." * nodo.level) + (nodo.module or ""))
        elif isinstance(nodo, ast.Import):
            nomi.update(a.name for a in nodo.names)
    return nomi


def file_di(voce: str) -> list[Path]:
    p = SRC / voce
    return [p] if p.is_file() else sorted(p.rglob("*.py"))


@pytest.mark.parametrize("voce", INDIPENDENTI)
def test_nessuna_dipendenza_dagli_scenari(voce):
    for f in file_di(voce):
        for nome in importazioni(f):
            assert "scenari" not in nome, f"{f.relative_to(SRC)} importa {nome}"


@pytest.mark.parametrize("voce", ["guardiano", "orchestratore", "watchdog", "trappola"])
def test_i_componenti_non_parlano_con_la_rete(voce):
    # solo adattatori e client del modello fanno chiamate HTTP
    for f in file_di(voce):
        assert "httpx" not in importazioni(f), (
            f"{f.relative_to(SRC)} usa httpx direttamente"
        )


def test_il_prompt_del_pianificatore_non_dipende_da_uno_scenario():
    # ruolo, regole ed esempi del dominio li dà lo scenario: il nucleo da solo non parla di TicketFlow
    from honeytwin.contratti import DescrizioneStrumento, RichiestaOperatore
    from honeytwin.llm.ollama import ModelloFinto
    from honeytwin.orchestratore import Pianificatore

    llm = ModelloFinto([{"role": "assistant", "content": '{"passi": []}'}])
    strumenti = [
        DescrizioneStrumento(
            nome="cerca", descrizione="cerca qualcosa", parametri={}, effetto="lettura"
        )
    ]
    Pianificatore(llm, strumenti).pianifica(RichiestaOperatore(testo="x"))
    messaggi = llm.ricevuti[0]["messaggi"]
    assert len(messaggi) == 2, (
        "senza scenario: solo il messaggio system e la richiesta, nessun esempio"
    )
    assert "TicketFlow" not in messaggi[0]["content"]
    assert "- cerca: cerca qualcosa" in messaggi[0]["content"]


def test_lo_schema_predefinito_del_lettore_non_dipende_da_uno_scenario():
    # lo schema dei ticket sta nello scenario TicketFlow: l'esecutore da solo usa uno schema generico
    import inspect

    from honeytwin.orchestratore import Esecutore

    schema = inspect.signature(Esecutore).parameters["schema"].default
    assert schema.__module__.startswith("honeytwin.orchestratore")
    assert list(schema.model_fields) == ["riassunto"]
