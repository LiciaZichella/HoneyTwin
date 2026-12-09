"""Registro delle decisioni del guardiano dei permessi.

Ogni chiamata a un tool, consentita o negata, diventa una riga JSON (formato JSONL):
quale strumento, con quali argomenti e con quale provenienza, quale regola ha deciso
e perché. Si collega al guardiano tramite su_decisione.
"""

from __future__ import annotations

import json
from pathlib import Path

from ..contratti import ChiamataStrumento, Decisione, adesso


class RegistroDecisioni:
    def __init__(self, percorso: str | Path):
        self.percorso = Path(percorso)

    def __call__(self, chiamata: ChiamataStrumento, decisione: Decisione) -> None:
        self.percorso.parent.mkdir(parents=True, exist_ok=True)
        riga = {
            "istante": adesso().isoformat(),
            "strumento": chiamata.strumento,
            "argomenti": {
                nome: {"valore": v.valore, "provenienza": v.provenienza.value}
                for nome, v in chiamata.argomenti.items()
            },
            "consentita": decisione.consentita,
            "regola": decisione.regola,
            "motivo": decisione.motivo,
        }
        with self.percorso.open("a", encoding="utf-8") as f:
            f.write(json.dumps(riga, ensure_ascii=False, default=str) + "\n")
