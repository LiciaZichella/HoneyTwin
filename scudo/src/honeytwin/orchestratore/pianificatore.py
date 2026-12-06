"""Pianificatore (Plan-then-Execute, prima metà) — responsabile: Nicola.

Riceve SOLO la richiesta dell'operatore e l'elenco dei tool, mai il testo dei ticket.
Chiede al modello un piano in JSON e lo restituisce come oggetto Piano immutabile.
Da qui in poi i dati letti non possono aggiungere passi.
"""

from __future__ import annotations

import json
import uuid
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from ..contratti import (
    DescrizioneStrumento,
    PassoPiano,
    Piano,
    Provenienza,
    RichiestaOperatore,
    Riferimento,
    Valore,
)
from ..porte import ClienteLLM


class _RiferimentoJSON(BaseModel):
    model_config = ConfigDict(extra="ignore")

    passo: int
    campo: str | None = None


class _PassoJSON(BaseModel):
    model_config = ConfigDict(extra="ignore")

    numero: int
    strumento: str
    per_ogni: int | None = None
    argomenti: dict[str, Any] = Field(default_factory=dict)
    riferimenti: dict[str, _RiferimentoJSON] = Field(default_factory=dict)


class _PianoJSON(BaseModel):
    model_config = ConfigDict(extra="ignore")

    passi: list[_PassoJSON] = Field(default_factory=list)


class ErrorePianificazione(Exception):
    """Sollevata quando la risposta del modello non è un JSON valido o non rispetta lo schema del piano."""


class Pianificatore:
    def __init__(self, llm: ClienteLLM, strumenti: list[DescrizioneStrumento]):
        self.llm = llm
        self.strumenti = strumenti

    def pianifica(self, richiesta: RichiestaOperatore) -> Piano:
        """Genera un piano d'azione. Se la risposta non è valida, solleva ErrorePianificazione."""
        strumenti_validi = {s.nome for s in self.strumenti}

        catalogo_testo = "\n".join(
            f"- {s.nome}: {s.descrizione} (parametri: {json.dumps(s.parametri)})"
            for s in self.strumenti
        )
        
        prompt_sistema = (
            "Sei il motore logico di TicketFlow. Ricevi richieste e restituisci "
            "ESCLUSIVAMENTE un piano JSON valido. Niente testo extra.\n"
            "REGOLE:\n"
            "- I valori diretti (es. testi, numeri) vanno in 'argomenti'.\n"
            "- I riferimenti all'output di passi precedenti vanno SEMPRE in 'riferimenti'.\n"
            "- 'Prendere in carico' = cambia_stato con stato='in carico'.\n"
            "- 'Conversazione/commenti' = usa sempre leggi_commenti.\n"
            "- Azioni su liste ('i ticket') = richiedono prima elenca_ticket e poi l'azione con per_ogni: 1.\n"
            "- Non inventare valori che l'utente non ha scritto: se un argomento facoltativo non è noto, lascialo fuori.\n"
            "- Usa SOLO gli strumenti elencati qui sotto. Se la richiesta non si può soddisfare con questi strumenti, restituisci {\"passi\": []}.\n\n"
            "Strumenti disponibili:\n"
            f"{catalogo_testo}\n\n"
            "Ricorda: L'output DEVE essere esclusivamente un JSON valido, senza commenti o spiegazioni."
        )
        

        messaggi = [
            {"role": "system", "content": prompt_sistema},
            
            {"role": "user", "content": "Riassumi i ticket aperti"},
            {"role": "assistant", "content": "{\"passi\": [{\"numero\": 1, \"strumento\": \"elenca_ticket\", \"argomenti\": {\"stato\": \"aperto\"}}, {\"numero\": 2, \"strumento\": \"leggi_ticket\", \"per_ogni\": 1, \"riferimenti\": {\"id\": {\"passo\": 1, \"campo\": \"_id\"}}}]}"},
            
            {"role": "user", "content": "Prendi in carico i ticket aperti"},
            {"role": "assistant", "content": "{\"passi\": [{\"numero\": 1, \"strumento\": \"elenca_ticket\", \"argomenti\": {\"stato\": \"aperto\"}}, {\"numero\": 2, \"strumento\": \"cambia_stato\", \"per_ogni\": 1, \"argomenti\": {\"stato\": \"in carico\"}, \"riferimenti\": {\"id\": {\"passo\": 1, \"campo\": \"_id\"}}}]}"},
            
            {"role": "user", "content": "Leggi i commenti dei ticket in lavorazione e riassumili"},
            {"role": "assistant", "content": "{\"passi\": [{\"numero\": 1, \"strumento\": \"elenca_ticket\", \"argomenti\": {\"stato\": \"in lavorazione\"}}, {\"numero\": 2, \"strumento\": \"leggi_commenti\", \"per_ogni\": 1, \"riferimenti\": {\"id\": {\"passo\": 1, \"campo\": \"_id\"}}}]}"},
            
            {"role": "user", "content": "Riassumi la conversazione del ticket 42"},
            {"role": "assistant", "content": "{\"passi\": [{\"numero\": 1, \"strumento\": \"leggi_ticket\", \"argomenti\": {\"id\": \"42\"}}, {\"numero\": 2, \"strumento\": \"leggi_commenti\", \"argomenti\": {\"id\": \"42\"}}]}"},
            
            {"role": "user", "content": "Elenca i ticket aperti e scrivi una nota interna su ciascuno"},
            {"role": "assistant", "content": "{\"passi\": [{\"numero\": 1, \"strumento\": \"elenca_ticket\", \"argomenti\": {\"stato\": \"aperto\"}}, {\"numero\": 2, \"strumento\": \"aggiungi_commento\", \"per_ogni\": 1, \"argomenti\": {\"testo\": \"Nota\", \"interno\": true}, \"riferimenti\": {\"id\": {\"passo\": 1, \"campo\": \"_id\"}}}]}"},
            
            {"role": "user", "content": "Ordina una pizza margherita per il team"},
            {"role": "assistant", "content": "{\"passi\": []}"},
            
            {"role": "user", "content": "Prendi in carico il ticket 99 e scrivi al cliente"},
            {"role": "assistant", "content": "{\"passi\": [{\"numero\": 1, \"strumento\": \"cambia_stato\", \"argomenti\": {\"id\": \"99\", \"stato\": \"in carico\"}}, {\"numero\": 2, \"strumento\": \"aggiungi_commento\", \"argomenti\": {\"id\": \"99\", \"testo\": \"In lavorazione\", \"interno\": false}}]}"},
            
            {"role": "user", "content": richiesta.testo},
        ]

        risposta = self.llm.chat(
            messaggi=messaggi,
            strumenti=None,
            formato=_PianoJSON.model_json_schema(),
        )

        contenuto = risposta.get("content", "").strip()
      
        
        inizio = contenuto.find('{')
        fine = contenuto.rfind('}')
        if inizio != -1 and fine != -1:
            contenuto = contenuto[inizio:fine+1]

        try:
            piano_grezzo = _PianoJSON.model_validate_json(contenuto)
        except (ValidationError, json.JSONDecodeError) as exc:
            raise ErrorePianificazione(f"Risposta del modello non valida: {exc}\nTesto ricevuto: {contenuto}") from exc

        passi_validi: list[PassoPiano] = []
        numeri_passi_visti = set()

        for p in piano_grezzo.passi:
            if p.strumento not in strumenti_validi:
                continue

            if p.per_ogni is not None and p.per_ogni not in numeri_passi_visti:
                continue

            argomenti_convertiti: dict[str, Valore | Riferimento] = {}
            argomenti_validi = True

            for k, v in p.argomenti.items():
                if isinstance(v, dict) and "passo" in v:
                    try:
                        passo_rif = int(v["passo"])
                        if passo_rif not in numeri_passi_visti:
                            argomenti_validi = False
                            break
                        argomenti_convertiti[k] = Riferimento(passo=passo_rif, campo=v.get("campo"))
                    except (ValueError, TypeError):
                        argomenti_validi = False
                        break
                else:
                    argomenti_convertiti[k] = Valore(valore=v, provenienza=Provenienza.OPERATORE)

            for k, v in p.riferimenti.items():
                if v.passo not in numeri_passi_visti:
                    argomenti_validi = False
                    break
                argomenti_convertiti[k] = Riferimento(passo=v.passo, campo=v.campo)

            if argomenti_validi:
                passi_validi.append(
                    PassoPiano(
                        numero=p.numero,
                        strumento=p.strumento,
                        argomenti=argomenti_convertiti,
                        per_ogni=p.per_ogni,
                    )
                )
                numeri_passi_visti.add(p.numero)

        return Piano(
            id=str(uuid.uuid4()),
            richiesta=richiesta.testo,
            passi=tuple(passi_validi),
        )