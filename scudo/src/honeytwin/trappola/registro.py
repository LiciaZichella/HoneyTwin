"""Registro delle azioni tentate nella trappola — responsabile: Vincenzo.

Osservatore che scrive ogni evento come una riga JSON (formato JSONL), così il
registro si rilegge facilmente per l'analisi e per i grafici.
"""

from __future__ import annotations

from pathlib import Path

from ..contratti import EventoTrappola
from ..porte import Osservatore


class RegistroJSONL(Osservatore):
    def __init__(self, percorso: str | Path):
        self.percorso = Path(percorso)

    def notifica(self, evento: EventoTrappola) -> None:
        """Aggiunge una riga: evento.model_dump_json(). Crea la cartella se non c'è."""
        raise NotImplementedError

    def leggi(self, sessione: str | None = None) -> list[EventoTrappola]:
        """Rilegge gli eventi, eventualmente solo quelli di una sessione."""
        raise NotImplementedError
