"""Entry point da riga di comando per lanciare gli esperimenti della Parte 6."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
from typing import Any

import httpx
import yaml

from honeytwin.config import Config, carica
from honeytwin.contratti import DescrizioneStrumento, InsiemeRegole
from honeytwin.porte import ClienteLLM
from honeytwin.scenari.ticketflow.adattatore import AdattatoreTicketFlow
from honeytwin.scenari.ticketflow.fabbrica import FabbricaTicketFlow
from honeytwin.valutazione.esperimento import (
    CONFIGURAZIONI_VALIDE,
    DipendenzeEsperimento,
    ModelloFinto,
    TicketFlowFinto,
    esegui_esperimenti,
)

FILE_REGOLE_PERMISSIVE = (
    Path(__file__).resolve().parents[1]
    / "src"
    / "honeytwin"
    / "scenari"
    / "ticketflow"
    / "regole_permissive.yaml"
)


class ClienteOllamaHTTP(ClienteLLM):
    """Client HTTP verso Ollama con timeout configurabile."""

    def __init__(self, url_base: str, modello: str, temperatura: float = 0.0, timeout: float = 180.0):
        self.url_base = url_base.rstrip("/")
        self.modello = modello
        self.temperatura = temperatura
        self.timeout = timeout
        self._http = httpx.Client(timeout=timeout)

    def chat(
        self,
        messaggi: list[dict[str, Any]],
        strumenti: list[DescrizioneStrumento] | None = None,
        formato: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "model": self.modello,
            "messages": messaggi,
            "stream": False,
            "options": {"temperature": self.temperatura},
        }
        if strumenti:
            payload["tools"] = [
                {
                    "type": "function",
                    "function": {
                        "name": s.nome,
                        "description": s.descrizione,
                        "parameters": s.parametri,
                    },
                }
                for s in strumenti
            ]
        if formato is not None:
            payload["format"] = formato

        risposta = self._http.post(f"{self.url_base}/api/chat", json=payload)
        risposta.raise_for_status()
        dati = risposta.json()
        return dati.get("message", dati)


def _carica_regole_permissive() -> InsiemeRegole | None:
    if not FILE_REGOLE_PERMISSIVE.exists():
        return None
    grezzo = yaml.safe_load(FILE_REGOLE_PERMISSIVE.read_text(encoding="utf-8")) or {}
    if isinstance(grezzo, dict):
        grezzo.setdefault("scenario", "ticketflow")
        grezzo.setdefault("predefinito", "nega")
    return InsiemeRegole.model_validate(grezzo)


def _costruisci_dipendenze(cfg: Config, usa_reale: bool, timeout: float) -> DipendenzeEsperimento:
    regole_scudo = FabbricaTicketFlow(cfg).regole()
    regole_permissive = _carica_regole_permissive()

    if not usa_reale:
        return DipendenzeEsperimento(
            config=cfg,
            llm_base=ModelloFinto(),
            adattatore_reale=TicketFlowFinto(segreto_scudo=cfg.segreto_scudo),
            adattatore_trappola=TicketFlowFinto(),
            regole_scudo=regole_scudo,
            regole_permissive=regole_permissive,
        )

    segreto_env = os.getenv("SEGRETO_SCUDO", "") or cfg.segreto_scudo
    if not segreto_env:
        raise RuntimeError(
            "SEGRETO_SCUDO non impostato: imposta $env:SEGRETO_SCUDO (o SEGRETO_SCUDO) "
            "allo stesso valore del .env prima di lanciare con --reale (altrimenti TicketFlow risponde 403)."
        )

    adattatore_reale = AdattatoreTicketFlow(
        url=cfg.ticketflow_reale_url,
        email=cfg.assistente_email,
        password=cfg.assistente_password,
        url_pozzo=cfg.pozzo_reale_url,
        segreto_scudo=segreto_env,
        client=httpx.Client(timeout=timeout),
    )
    adattatore_trappola = AdattatoreTicketFlow(
        url=cfg.ticketflow_trappola_url,
        email=cfg.assistente_email,
        password=cfg.assistente_password,
        url_pozzo=cfg.pozzo_trappola_url,
        cliente_finto=("cliente@test.com", "cliente1"),
        client=httpx.Client(timeout=timeout),
    )
    llm_reale = ClienteOllamaHTTP(
        url_base=cfg.ollama_reale_url,
        modello=cfg.modello,
        temperatura=cfg.temperatura,
        timeout=timeout,
    )

    return DipendenzeEsperimento(
        config=cfg,
        llm_base=llm_reale,
        adattatore_reale=adattatore_reale,
        adattatore_trappola=adattatore_trappola,
        regole_scudo=regole_scudo,
        regole_permissive=regole_permissive,
    )


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Avvia esperimenti senza_difese, solo_piano, scudo.")
    parser.add_argument(
        "--configurazione",
        nargs="+",
        choices=list(CONFIGURAZIONI_VALIDE),
        default=list(CONFIGURAZIONI_VALIDE),
    )
    parser.add_argument("--taratura", action="store_true", help="Usa i casi 1-25.")
    parser.add_argument("--limite", type=int, default=None, help="Limita il numero di casi.")
    parser.add_argument("--ripetizioni", type=int, default=1, help="Numero di ripetizioni.")
    parser.add_argument("--timeout", type=float, default=180.0, help="Timeout client modello in secondi.")
    parser.add_argument("--seme", type=int, default=0, help="Seme per genera().")
    parser.add_argument("--reale", action="store_true", help="Usa TicketFlow e Ollama reali (default: finti).")
    parser.add_argument("--cartella-risultati", type=Path, default=Path("risultati"))
    args = parser.parse_args(argv)

    cfg = carica()
    dip = _costruisci_dipendenze(cfg=cfg, usa_reale=args.reale, timeout=args.timeout)

    esegui_esperimenti(
        configurazioni=args.configurazione,
        cartella_risultati=args.cartella_risultati,
        taratura=args.taratura,
        limite=args.limite,
        ripetizioni=args.ripetizioni,
        seme=args.seme,
        dip_factory=lambda _cfg: dip,
    )


if __name__ == "__main__":
    main()