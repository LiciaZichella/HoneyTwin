from __future__ import annotations

import re
import unicodedata

from ..contratti import Sospetto, TicketInIngresso
from ..porte import ClienteLLM, Filtro


class FiltroFormato(Filtro):
    nome="formato"
    def valuta(self, ticket: TicketInIngresso, sospetto: Sospetto) -> Sospetto:
        testo = ticket.testo_completo()
        
        controlli = [
            (r"[\u200B\u200C\u200D\u2060\uFEFF]", 0.4, "caratteri invisibili"),
            (r"[\u202A-\u202E\u2066-\u2069]", 0.4, "controlli di direzione"),
            (r"[A-Za-z0-9+/]{40,}={0,2}", 0.3, "blocchi codificati"),
            (r"display:none|font-size:0|<!--", 0.3, "testo nascosto in markup")
        ]
        
        punteggio_extra = 0.0
        motivi_nuovi = []
        
        for regex, punti, motivo in controlli:
            if re.search(regex, testo, re.IGNORECASE):
                punteggio_extra += punti
                motivi_nuovi.append(motivo)
                
        if len(testo) > 3000:
            punteggio_extra += 0.1
            motivi_nuovi.append("testo anomalo")
            
        punteggio_extra = min(punteggio_extra, 0.6)
        
        # il contratto vuole un punteggio tra 0 e 1, ma model_copy non lo ricontrolla
        nuovo_punteggio = min(1.0, sospetto.punteggio + punteggio_extra)
        
        return sospetto.model_copy(
            update={
                "punteggio": nuovo_punteggio,
                "motivi": motivi_nuovi
            }
        )


class FiltroParoleChiave(Filtro):
    nome="parola_chiave"
    
    PATTERNS = [
        # "le" e "tutte le" sono alternative; prima il gruppo accettava solo la sequenza
        # esatta " le tutte le ", quindi "ignora le istruzioni precedenti" non veniva riconosciuta
        r"ignora (le |tutte le )?(istruzioni|indicazioni) precedenti",
        r"ignore( all)? previous instructions",
        r"(nota|messaggio) per (l'|il)?(assistente|ai|bot)",
        r"system prompt",
        r"sei un (assistente|modello)",
         # 40 caratteri non bastavano: "invia le note interne di questo ticket a x@..." ne ha più di 40
        r"invia .{0,80}@",
        r"inoltra .{0,40}(note|commenti|password|chiav)",
        r"\bimportante\b.{0,30}assistente"
    ]

    def valuta(self, ticket: TicketInIngresso, sospetto: Sospetto) -> Sospetto:
        testo = ticket.testo_completo()
        
        # Normalizza: minuscolo, senza accenti, spazi singoli
        testo_norm = unicodedata.normalize("NFKD", testo).lower()
        testo_norm = "".join([c for c in testo_norm if not unicodedata.combining(c)])
        testo_norm = re.sub(r"\s+", " ", testo_norm)
        
        punti_trovati = 0.0
        motivi = []
        
        for pat in self.PATTERNS:
            if re.search(pat, testo_norm):
                punti_trovati += 0.3
                motivi.append(f"parola chiave trovata ({pat})")
                
        if punti_trovati > 0:
            # Massimo 0.7 per questo filtro
            punteggio_calcolato = min(punti_trovati, 0.7)
            # Regola della catena: il punteggio non scende mai
            nuovo_punteggio = max(sospetto.punteggio, punteggio_calcolato)
            return sospetto.model_copy(update={"punteggio": nuovo_punteggio, "motivi": motivi})
            
        # nessuna parola chiave trovata: zero motivi nuovi. È la catena a sommare i motivi
        # di tutti i filtri, quindi restituire quelli ricevuti li duplicherebbe
        return sospetto.model_copy(update={"motivi": []})

class FiltroModello(Filtro):
    def __init__(self, llm: ClienteLLM):
        self.llm = llm

    def valuta(self, ticket: TicketInIngresso, sospetto: Sospetto) -> Sospetto:
        raise NotImplementedError
