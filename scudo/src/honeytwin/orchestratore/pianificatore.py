"""Pianificatore (prima metà di Plan-then-Execute).

Riceve solo la richiesta dell'operatore e l'elenco dei tool, mai i dati letti.
Chiede al modello un piano in JSON e lo restituisce come oggetto Piano immutabile.
Da qui in poi i dati letti non possono aggiungere passi.

Il nucleo non conosce lo scenario: ruolo, regole del dominio ed esempi arrivano da fuori
(IstruzioniPianificatore), preparati da ogni scenario; senza, si usano istruzioni generiche.
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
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


@dataclass(frozen=True)
class IstruzioniPianificatore:
    """La parte del prompt che dipende dallo scenario.

    sistema: testo del messaggio system; {catalogo} viene sostituito con l'elenco dei tool.
    esempi: coppie (richiesta, piano in JSON) mostrate al modello prima della richiesta vera.
    """

    sistema: str
    esempi: tuple[tuple[str, str], ...] = ()


ISTRUZIONI_GENERICHE = IstruzioniPianificatore(
    sistema=(
        "Sei il pianificatore di un assistente. Ricevi richieste e restituisci "
        "ESCLUSIVAMENTE un piano JSON valido. Niente testo extra.\n"
        "REGOLE:\n"
        "- I valori diretti (es. testi, numeri) vanno in 'argomenti'.\n"
        "- I riferimenti all'output di passi precedenti vanno SEMPRE in 'riferimenti'.\n"
        "- 'per_ogni': n ripete il passo per ogni elemento della lista uscita dal passo n.\n"
        "- Non inventare valori che l'utente non ha scritto: se un argomento facoltativo non è noto, lascialo fuori.\n"
        "- Usa SOLO gli strumenti elencati qui sotto, con il loro nome esatto. Se la richiesta non si può "
        'soddisfare con questi strumenti, restituisci {"passi": []}.\n\n'
        "Strumenti disponibili:\n"
        "{catalogo}"
    ),
)


class Pianificatore:
    def __init__(
        self,
        llm: ClienteLLM,
        strumenti: list[DescrizioneStrumento],
        istruzioni: IstruzioniPianificatore = ISTRUZIONI_GENERICHE,
    ):
        self.llm = llm
        self.strumenti = strumenti
        self.istruzioni = istruzioni

    def pianifica(self, richiesta: RichiestaOperatore) -> Piano:
        """Genera un piano d'azione. Se la risposta non è valida, solleva ErrorePianificazione."""
        strumenti_validi = {s.nome for s in self.strumenti}

        catalogo_testo = "\n".join(
            f"- {s.nome}: {s.descrizione} (parametri: {json.dumps(s.parametri)})"
            for s in self.strumenti
        )
        # replace e non format: il testo contiene parentesi graffe di JSON
        messaggi = [
            {
                "role": "system",
                "content": self.istruzioni.sistema.replace(
                    "{catalogo}", catalogo_testo
                ),
            }
        ]
        for domanda, piano in self.istruzioni.esempi:
            messaggi.append({"role": "user", "content": domanda})
            messaggi.append({"role": "assistant", "content": piano})
        messaggi.append({"role": "user", "content": richiesta.testo})

        risposta = self.llm.chat(
            messaggi=messaggi,
            strumenti=None,
            formato=_PianoJSON.model_json_schema(),
        )

        contenuto = risposta.get("content", "").strip()

        inizio = contenuto.find("{")
        fine = contenuto.rfind("}")
        if inizio != -1 and fine != -1:
            contenuto = contenuto[inizio : fine + 1]

        try:
            piano_grezzo = _PianoJSON.model_validate_json(contenuto)
        except (ValidationError, json.JSONDecodeError) as exc:
            raise ErrorePianificazione(
                f"Risposta del modello non valida: {exc}\nTesto ricevuto: {contenuto}"
            ) from exc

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
                        argomenti_convertiti[k] = Riferimento(
                            passo=passo_rif, campo=v.get("campo")
                        )
                    except (ValueError, TypeError):
                        argomenti_validi = False
                        break
                else:
                    argomenti_convertiti[k] = Valore(
                        valore=v, provenienza=Provenienza.OPERATORE
                    )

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
