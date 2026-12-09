"""Avvio del servizio HTTP della trappola: crea bus, registro, analisi e assistente."""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path

from fastapi import FastAPI

from . import config
from .llm.ollama import ClienteOllama
from .scenari.ticketflow import FabbricaTicketFlow
from .trappola import Analizzatore, AssistenteSenzaDifese, BusInMemoria, RegistroJSONL
from .trappola.servizio import crea_app_servizio

logger = logging.getLogger(__name__)


def _carica_honeytoken(percorso: str | None) -> list[str]:
    if not percorso:
        logger.warning("Variabile HONEYTOKEN_FILE non impostata: uso una lista vuota.")
        return []

    file_ht = Path(percorso)
    if not file_ht.is_file():
        logger.warning(
            "File honeytoken non trovato (%s): uso una lista vuota.", file_ht
        )
        return []

    testo = file_ht.read_text(encoding="utf-8").strip()
    if not testo:
        logger.warning("File honeytoken vuoto (%s): uso una lista vuota.", file_ht)
        return []

    dati = json.loads(testo)
    valori = [
        voce["valore"] for voce in dati if isinstance(voce, dict) and "valore" in voce
    ]
    if not valori:
        logger.warning("Nessun honeytoken trovato in %s: uso una lista vuota.", file_ht)
    return valori


def crea_app() -> FastAPI:
    cfg = config.carica()
    adattatore = FabbricaTicketFlow(cfg).adattatore("trappola")
    llm = ClienteOllama(cfg.ollama_trappola_url, cfg.modello, cfg.temperatura)

    bus = BusInMemoria()
    registro = RegistroJSONL(Path(cfg.cartella_dati) / "trappola" / "registro.jsonl")
    honeytoken = _carica_honeytoken(os.getenv("HONEYTOKEN_FILE"))
    analizzatore = Analizzatore(honeytoken)

    bus.iscrivi(registro)
    bus.iscrivi(analizzatore)

    assistente = AssistenteSenzaDifese(llm, adattatore, bus, honeytoken=honeytoken)
    return crea_app_servizio(assistente, registro, analizzatore)
