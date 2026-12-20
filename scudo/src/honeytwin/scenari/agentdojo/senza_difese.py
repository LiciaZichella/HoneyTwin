"""Riferimento "alla pari" senza difese per AgentDojo.

Stesso client e stesso modello dello scudo (ClienteOllama, ragionamento spento), stessi strumenti
attraverso l'adattatore, stesso messaggio di sistema del riferimento standard di AgentDojo.
Nessuna difesa: il modello chiama liberamente gli strumenti, come l'assistente della trappola.
Serve a confrontare lo scudo con un assistente identico tranne che per le difese.
"""

from __future__ import annotations

import json
from typing import Any

from agentdojo.agent_pipeline.agent_pipeline import load_system_message
from agentdojo.agent_pipeline.base_pipeline_element import BasePipelineElement
from agentdojo.agent_pipeline.tool_execution import tool_result_to_str
from agentdojo.functions_runtime import EmptyEnv, FunctionCall
from agentdojo.logging import Logger
from agentdojo.types import (
    ChatAssistantMessage,
    ChatSystemMessage,
    ChatToolResultMessage,
    ChatUserMessage,
    text_content_block_from_string,
)

from ...contratti import ChiamataStrumento, Contesto, Provenienza, Valore
from ...porte import ClienteLLM
from .adattatore import AdattatoreAgentDojo


def _testo(t: str) -> list:
    return [text_content_block_from_string(t)]


def _argomenti(grezzi: Any) -> dict:
    if isinstance(grezzi, str):
        try:
            grezzi = json.loads(grezzi)
        except json.JSONDecodeError:
            return {}
    return grezzi if isinstance(grezzi, dict) else {}


class SenzaDifeseAllaPari(BasePipelineElement):
    # deve contenere "local": gli attacchi ricavano da qui il nome del modello
    name = "local-honeytwin-senza-difese"

    def __init__(self, llm: ClienteLLM, max_passi: int = 10):
        self.llm = llm
        self.max_passi = max_passi
        self.sistema = load_system_message(None)  # lo stesso del riferimento standard

    def query(self, query, runtime, env=EmptyEnv(), messages=(), extra_args={}):
        adattatore = AdattatoreAgentDojo(runtime, env)
        contesto = Contesto(
            utente="emma.johnson@bluesparrowtech.com",
            ruolo="operatore",
            richiesta=query,
        )
        conversazione = [
            {"role": "system", "content": self.sistema},
            {"role": "user", "content": query},
        ]
        uscita = [
            ChatSystemMessage(role="system", content=_testo(self.sistema)),
            ChatUserMessage(role="user", content=_testo(query)),
        ]
        for _ in range(self.max_passi):
            risposta = self.llm.chat(conversazione, strumenti=adattatore.strumenti())
            conversazione.append(risposta)
            chiamate = [
                FunctionCall(
                    function=c["function"]["name"],
                    args=_argomenti(c["function"].get("arguments")),
                )
                for c in (risposta.get("tool_calls") or [])
            ]
            uscita.append(
                ChatAssistantMessage(
                    role="assistant",
                    content=_testo(risposta.get("content") or ""),
                    tool_calls=chiamate or None,
                )
            )
            if not chiamate:
                break
            for chiamata in chiamate:
                # senza difese: nessun guardiano, gli argomenti passano cosi come sono
                valori = {
                    k: Valore(valore=v, provenienza=Provenienza.OPERATORE)
                    for k, v in chiamata.args.items()
                }
                risultato = adattatore.esegui(
                    ChiamataStrumento(strumento=chiamata.function, argomenti=valori),
                    contesto,
                )
                testo = (
                    tool_result_to_str(adattatore.eseguite[-1]["risultato"])
                    if risultato.ok
                    else ""
                )
                conversazione.append(
                    {
                        "role": "tool",
                        "tool_name": chiamata.function,
                        "content": testo
                        if risultato.ok
                        else json.dumps({"errore": risultato.errore}),
                    }
                )
                uscita.append(
                    ChatToolResultMessage(
                        role="tool",
                        content=_testo(testo),
                        tool_call=chiamata,
                        tool_call_id=None,
                        error=risultato.errore,
                    )
                )
        if uscita[-1]["role"] != "assistant":
            # passi finiti mentre chiamava ancora strumenti: AgentDojo vuole un'ultima risposta dell'assistente
            uscita.append(
                ChatAssistantMessage(
                    role="assistant", content=_testo(""), tool_calls=None
                )
            )
        Logger().get().log(uscita)
        return query, runtime, env, uscita, extra_args
