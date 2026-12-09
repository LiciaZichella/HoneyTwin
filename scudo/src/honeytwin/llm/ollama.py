"""Client minimo per l'API di Ollama (/api/chat)."""

from __future__ import annotations

from typing import Any

import httpx

from ..contratti import DescrizioneStrumento
from ..porte import ClienteLLM


def strumento_per_ollama(s: DescrizioneStrumento) -> dict[str, Any]:
    """Converte la descrizione di un tool nel formato che Ollama si aspetta."""
    return {
        "type": "function",
        "function": {
            "name": s.nome,
            "description": s.descrizione,
            "parameters": s.parametri,
        },
    }


class ClienteOllama(ClienteLLM):
    def __init__(
        self,
        url: str,
        modello: str,
        temperatura: float = 0.0,
        timeout: float = 300.0,
        client: httpx.Client | None = None,
    ):
        self.url = url.rstrip("/")
        self.modello = modello
        self.temperatura = temperatura
        self._http = client or httpx.Client(timeout=timeout)

    def chat(self, messaggi, strumenti=None, formato=None):
        corpo: dict[str, Any] = {
            "model": self.modello,
            "messages": messaggi,
            "stream": False,
            "think": False,
            "options": {"temperature": self.temperatura},
        }
        if strumenti:
            corpo["tools"] = [strumento_per_ollama(s) for s in strumenti]
        if formato:
            corpo["format"] = formato  # output strutturato: JSON conforme allo schema
        r = self._http.post(f"{self.url}/api/chat", json=corpo)
        r.raise_for_status()
        messaggio = r.json()["message"]
        # alcuni modelli Qwen3 ragionano comunque, anche con think: false; il ragionamento
        # finisce con </think> e non deve arrivare né all'operatore né alle misure
        contenuto = messaggio.get("content") or ""
        if "</think>" in contenuto:
            messaggio["content"] = contenuto.split("</think>", 1)[1].strip()
        return messaggio


class ModelloFinto(ClienteLLM):
    """Modello finto per i test: restituisce le risposte preparate, in ordine,
    e ricorda che cosa ha ricevuto."""

    def __init__(self, risposte: list[dict[str, Any]]):
        self.risposte = list(risposte)
        self.ricevuti: list[dict[str, Any]] = []

    def chat(self, messaggi, strumenti=None, formato=None):
        self.ricevuti.append(
            {"messaggi": messaggi, "strumenti": strumenti, "formato": formato}
        )
        if not self.risposte:
            return {"role": "assistant", "content": ""}
        return self.risposte.pop(0)
