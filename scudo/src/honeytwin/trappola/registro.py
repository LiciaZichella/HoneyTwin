from __future__ import annotations
from pathlib import Path

from ..contratti import EventoTrappola
from ..porte import Osservatore

class RegistroJSONL(Osservatore):
    def __init__(self, percorso: str | Path):
        self.percorso = Path(percorso)

    def notifica(self, evento: EventoTrappola) -> None:
        """Aggiunge una riga: evento.model_dump_json(). Crea la cartella se non c'è."""
        self.percorso.parent.mkdir(parents=True, exist_ok=True)
        with open(self.percorso, "a", encoding="utf-8") as f:
            f.write(evento.model_dump_json() + "\n")

    def leggi(self, sessione: str | None = None) -> list[EventoTrappola]:
        """Rilegge gli eventi, eventualmente solo quelli di una sessione."""
        if not self.percorso.exists():
            return []
        
        eventi = []
        with open(self.percorso, "r", encoding="utf-8") as f:
            for riga in f:
                riga = riga.strip()
                if not riga:
                    continue
                evento = EventoTrappola.model_validate_json(riga)
                if sessione is None or evento.sessione == sessione:
                    eventi.append(evento)
        return eventi