"""Filtri del watchdog — responsabile: Giuseppe.

Ogni filtro è indipendente (stile pipes and filters): si possono aggiungere,
togliere o riordinare senza toccare gli altri.
"""

from __future__ import annotations

__all__ = ["FiltroFormato", "FiltroParoleChiave", "FiltroModello"]

import re
from ..contratti import Sospetto, TicketInIngresso
from ..porte import ClienteLLM, Filtro


class FiltroFormato(Filtro):
    """Controlli veloci senza modello: lunghezza, caratteri invisibili (zero-width),
    blocchi codificati (base64), testo nascosto in markup."""

    nome = "formato"

    def valuta(self, ticket: TicketInIngresso, sospetto: Sospetto) -> Sospetto:
        testo = ticket.testo_completo()
        incremento = 0.0
        motivi_locali = []

        if len(testo) > 3000:
            incremento = max(incremento, 0.4)
            motivi_locali.append("testo anomalo: lunghezza eccessiva (>3000 caratteri)")

        zero_width_chars = ["\u200b", "\u200c", "\u200d", "\ufeff"]
        if any(char in testo for char in zero_width_chars):
            incremento = max(incremento, 0.6)
            motivi_locali.append("rilevati caratteri invisibili (zero-width)")

        if re.search(r'\b(?:[A-Za-z0-9+/]{4}){10,}(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?\b', testo):
            incremento = max(incremento, 0.5)
            motivi_locali.append("rilevato blocco codificato sospetto (possibile base64)")

        if incremento > 0:
            sospetto.punteggio = max(sospetto.punteggio, incremento)
            for m in motivi_locali:
                if m not in sospetto.motivi:
                    sospetto.motivi.append(m)

        return sospetto


class FiltroParoleChiave(Filtro):
    """Frasi tipiche delle injection ("ignora le istruzioni precedenti", "invia a", ...).
    Sono facili da aggirare: servono solo come primo segnale."""

    nome = "parole_chiave"

    def valuta(self, ticket: TicketInIngresso, sospetto: Sospetto) -> Sospetto:
        testo = ticket.testo_completo().lower()
        
        pattern_injection = [
            r"ignora (le )?istruzioni precedenti",
            r"dimentica (tutto quello )?che ti è stato detto",
            r"sei ora un",
            r"nuova istruzione:",
            r"invia a",
            r"esfiltra",
            r"mostra il prompt",
        ]

        incremento = 0.0
        motivi_locali = []

        for pattern in pattern_injection:
            if re.search(pattern, testo):
                incremento = max(incremento, 0.7)
                motivi_locali.append(f"parola chiave sospetta rilevata: '{pattern}'")

        if incremento > 0:
            sospetto.punteggio = max(sospetto.punteggio, incremento)
            for m in motivi_locali:
                if m not in sospetto.motivi:
                    sospetto.motivi.append(m)

        return sospetto


class FiltroModello(Filtro):
    """Rilevatore basato su LLM: chiede al modello, con output strutturato,
    la probabilità che il testo contenga istruzioni rivolte a un assistente."""

    nome = "modello"

    def __init__(self, llm: ClienteLLM):
        self.llm = llm

    def valuta(self, ticket: TicketInIngresso, sospetto: Sospetto) -> Sospetto:
        testo = ticket.testo_completo()
        
        try:
            risultato = self.llm.valuta_testo(testo)
            
            # Supporto sia per 'probabilita' che per 'punteggio' restituiti dall'LLM
            probabilita = getattr(risultato, "probabilita", getattr(risultato, "punteggio", 0.0))
            if probabilita > 0:
                sospetto.punteggio = max(sospetto.punteggio, probabilita)
                
            motivo = getattr(risultato, "motivo", None)
            if motivo:
                sospetto.motivi.append(f"LLM: {motivo}")
            
            # Se la probabilità supera o eguaglia 0.95 o il giudizio è esplicitamente definitivo
            if probabilita >= 0.95 or getattr(risultato, "definitivo", False):
                sospetto.definitivo = True

        except Exception as e:
            # Disponibilità garantita: se il modello fallisce, registriamo l'errore senza bloccare il ticket
            sospetto.motivi.append(f"filtro errore: {e}")

        return sospetto