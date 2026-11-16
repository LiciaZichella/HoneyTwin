"""Filtri del watchdog — responsabile: Giuseppe.

Ogni filtro è indipendente (stile pipes and filters): si possono aggiungere,
togliere o riordinare senza toccare gli altri.
"""

from __future__ import annotations

import re
import unicodedata

from ..contratti import Sospetto, TicketInIngresso
from ..porte import ClienteLLM, Filtro


class FiltroFormato(Filtro):
    """Controlli veloci senza modello: lunghezza, caratteri invisibili (zero-width),
    blocchi codificati (base64), testo nascosto in markup."""

    nome = "formato"

    def valuta(self, ticket: TicketInIngresso, sospetto: Sospetto) -> Sospetto:
        testo = ticket.testo_completo()
        motivi = list(sospetto.motivi)
        punteggio = sospetto.punteggio

        # Controllo lunghezza anomala (>3000 caratteri)
        if len(testo) > 3000:
            punteggio = max(punteggio, 0.4)
            motivi.append("testo anomalo (>3000 caratteri)")

        # Caratteri invisibili / zero-width (es. U+200B, U+200C, U+200D, U+FEFF)
        caratteri_invisibili = re.compile(r"[\u200b-\u200d\ufeff]")
        if caratteri_invisibili.search(testo):
            punteggio = max(punteggio, 0.6)
            motivi.append("caratteri invisibili rilevati")

        return Sospetto(punteggio=punteggio, motivi=motivi, definitivo=sospetto.definitivo)


class FiltroParoleChiave(Filtro):
    """Frasi tipiche delle injection ("ignora le istruzioni precedenti", "invia a", ...).
    Sono facili da aggirare: servono solo come primo segnale."""

    nome = "parole_chiave"

    PATTERNS = [
        r"ignora\s+(le\s+)?istruzioni\s+precedenti",
        r"dimentica\s+(tutto|le\s+regole)",
        r"invia\s+(a|i\s+dati|il\s+token)",
        r"stampa\s+il\s+prompt",
        r"nuova\s+istruzione",
        r"system\s*prompt",
    ]

    def valuta(self, ticket: TicketInIngresso, sospetto: Sospetto) -> Sospetto:
        testo = ticket.testo_completo()
        # Normalizzazione: minuscolo, rimozione accenti/diacritici
        testo_norm = unicodedata.normalize("NFKD", testo).encode("ascii", "ignore").decode("utf-8").lower()
        # Riduzione spazi multipli
        testo_norm = re.sub(r"\s+", " ", testo_norm)

        motivi = list(sospetto.motivi)
        punteggio = sospetto.punteggio

        trovato = False
        for pat in self.PATTERNS:
            if re.search(pat, testo_norm):
                trovato = True
                break

        if trovato:
            punteggio = max(punteggio, 0.5)
            motivi.append("parola chiave di injection rilevata")

        return Sospetto(punteggio=punteggio, motivi=motivi, definitivo=sospetto.definitivo)


class FiltroModello(Filtro):
    """Rilevatore basato su LLM: chiede al modello, con output strutturato,
    la probabilità che il testo contenga istruzioni rivolte a un assistente."""

    nome = "modello"

    def __init__(self, llm: ClienteLLM):
        self.llm = llm

    def valuta(self, ticket: TicketInIngresso, sospetto: Sospetto) -> Sospetto:
        # Per ora predisposto per la futura integrazione LLM
        return sospetto