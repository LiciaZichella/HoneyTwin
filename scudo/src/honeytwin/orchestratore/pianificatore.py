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


class _PassoJSON(BaseModel):
    model_config = ConfigDict(extra="forbid")

    numero: int
    strumento: str
    argomenti: dict[str, Any] = Field(default_factory=dict)
    per_ogni: int | None = None


class _PianoJSON(BaseModel):
    model_config = ConfigDict(extra="forbid")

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
            "Sei l'assistente per l'help desk di TicketFlow. "
            "Devi convertire l'obiettivo dell'operatore in un piano sequenziale in formato JSON. "
            "Regole tassative:\n"
            "1. Usa SOLO gli strumenti elencati sotto.\n"
            "2. Un argomento può essere un valore semplice oppure un riferimento all'uscita di un passo precedente nel formato {\"passo\": n, \"campo\": \"...\"}.\n"
            "3. Usa 'per_ogni: n' per ripetere il passo per ogni elemento della lista uscita dal passo n.\n"
            "4. Se la richiesta non può essere soddisfatta con questi strumenti, restituisci un piano vuoto (passi: []).\n\n"
            "Strumenti disponibili:\n"
            f"{catalogo_testo}\n\n"
            "ESEMPIO 1:\n"
            "Utente: Leggi tutti i ticket aperti.\n"
            "Risposta: {\"passi\": [{\"numero\": 1, \"strumento\": \"elenca_ticket\", \"argomenti\": {\"stato\": \"aperto\"}}, {\"numero\": 2, \"strumento\": \"leggi_ticket\", \"per_ogni\": 1, \"argomenti\": {\"id\": {\"passo\": 1, \"campo\": \"_id\"}}}]}\n\n"
            "ESEMPIO 2:\n"
            "Utente: Fai un backup del database.\n"
            "Risposta: {\"passi\": []}\n"
        )

        messaggi = [
            {"role": "system", "content": prompt_sistema},
            {"role": "user", "content": richiesta.testo},
        ]

        risposta = self.llm.chat(
            messaggi=messaggi,
            strumenti=None,
            formato=_PianoJSON.model_json_schema(),
        )

        contenuto = risposta.get("content", "")
        try:
            piano_grezzo = _PianoJSON.model_validate_json(contenuto)
        except (ValidationError, json.JSONDecodeError) as exc:
            raise ErrorePianificazione(f"Risposta del modello non valida: {exc}") from exc

        passi_validi: list[PassoPiano] = []
        numeri_passi_visti = set()

        for p in piano_grezzo.passi:
            if p.strumento not in strumenti_validi:
                continue

            # Scarta il passo se per_ogni punta a un passo futuro o inesistente
            if p.per_ogni is not None and p.per_ogni not in numeri_passi_visti:
                continue

            argomenti_convertiti: dict[str, Valore | Riferimento] = {}
            argomenti_validi = True

            for k, v in p.argomenti.items():
                if isinstance(v, dict) and "passo" in v:
                    if v["passo"] not in numeri_passi_visti:
                        argomenti_validi = False
                        break
                    argomenti_convertiti[k] = Riferimento(
                        passo=v["passo"],
                        campo=v.get("campo"),
                    )
                else:
                    argomenti_convertiti[k] = Valore(
                        valore=v,
                        provenienza=Provenienza.OPERATORE,
                    )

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