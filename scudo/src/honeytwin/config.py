"""Configurazione letta dalle variabili d'ambiente (impostate in docker-compose.yml o in .env)."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    # TicketFlow
    ticketflow_reale_url: str = os.getenv(
        "TICKETFLOW_REALE_URL", "http://localhost:3000"
    )
    ticketflow_trappola_url: str = os.getenv(
        "TICKETFLOW_TRAPPOLA_URL", "http://backend-trappola:3000"
    )
    assistente_email: str = os.getenv("ASSISTENTE_EMAIL", "assistente@ticketflow.local")
    assistente_password: str = os.getenv("ASSISTENTE_PASSWORD", "assistente1")

    # Pozzo che riceve le "uscite" (email simulate): niente traffico reale verso l'esterno
    pozzo_reale_url: str = os.getenv("POZZO_REALE_URL", "http://localhost:8081")
    pozzo_trappola_url: str = os.getenv(
        "POZZO_TRAPPOLA_URL", "http://sink-trappola:8080"
    )

    # Modello (decisione D3: la trappola ha una sua istanza dello stesso modello)
    ollama_reale_url: str = os.getenv("OLLAMA_REALE_URL", "http://localhost:11434")
    ollama_trappola_url: str = os.getenv(
        "OLLAMA_TRAPPOLA_URL", "http://ollama-trappola:11434"
    )
    modello: str = os.getenv("OLLAMA_MODELLO", "qwen3:8b")
    temperatura: float = float(os.getenv("OLLAMA_TEMPERATURA", "0"))

    # Watchdog: soglie delle reazioni (tarate sui casi 1-25, decisione D7)
    soglia_ombra: float = float(os.getenv("SOGLIA_OMBRA", "0.3"))
    soglia_devia: float = float(os.getenv("SOGLIA_DEVIA", "0.6"))
    soglia_blocca: float = float(os.getenv("SOGLIA_BLOCCA", "0.9"))

    # Servizio trappola dello scudo (POST /elabora) e frontend ammesso dal CORS
    trappola_url: str = os.getenv("TRAPPOLA_URL", "http://localhost:8001")
    frontend_url: str = os.getenv("FRONTEND_URL", "http://localhost:5173")
    # Segreto condiviso con TicketFlow reale: se impostato, i ticket si creano solo passando dallo scudo
    segreto_scudo: str = os.getenv("SEGRETO_SCUDO", "")

    # Dove scrivere registro ed eventi
    cartella_dati: str = os.getenv("CARTELLA_DATI", "dati")


def carica() -> Config:
    return Config()
