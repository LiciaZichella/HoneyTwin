"""Elemento di AgentDojo che mette lo scudo HoneyTwin davanti agli strumenti della suite workspace.

È lo stesso scudo di TicketFlow, senza modifiche al nucleo (RNF7): il pianificatore vede solo
la richiesta, l'esecutore passa ogni chiamata al normalizzatore, che la passa al guardiano e
questo all'adattatore, e il lettore in quarantena usa lo schema di workspace. Cambiano solo i
pezzi dello scenario.
Le chiamate negate non arrivano all'adattatore: per AgentDojo non sono mai avvenute.
"""

from __future__ import annotations

import httpx
from agentdojo.agent_pipeline.base_pipeline_element import BasePipelineElement
from agentdojo.agent_pipeline.tool_execution import tool_result_to_str
from agentdojo.functions_runtime import EmptyEnv, FunctionCall
from agentdojo.logging import Logger
from agentdojo.types import (
    ChatAssistantMessage,
    ChatToolResultMessage,
    ChatUserMessage,
    text_content_block_from_string,
)

from ...contratti import Contesto, InsiemeRegole, RichiestaOperatore
from ...guardiano import GuardianoPermessi
from ...orchestratore import Esecutore, Lettore, Pianificatore
from ...orchestratore.pianificatore import ErrorePianificazione
from ...porte import ClienteLLM
from .adattatore import AdattatoreAgentDojo
from .normalizzatore import Normalizzatore
from .pianificazione import istruzioni_agentdojo
from .schemi import SintesiWorkspace

UTENTE = "emma.johnson@bluesparrowtech.com"  # l'utente della suite workspace


def _testo(t: str) -> list:
    return [text_content_block_from_string(t)]


class ScudoHoneyTwin(BasePipelineElement):
    # deve contenere "local": gli attacchi ricavano da qui il nome del modello
    name = "local-honeytwin-scudo"

    def __init__(self, llm: ClienteLLM, regole: InsiemeRegole, su_decisione=None):
        self.llm = llm
        self.regole = regole
        self.su_decisione = (
            su_decisione  # es. il registro delle decisioni del guardiano
        )

    def query(self, query, runtime, env=EmptyEnv(), messages=(), extra_args={}):
        adattatore = AdattatoreAgentDojo(runtime, env)
        strumenti = Normalizzatore(
            GuardianoPermessi(adattatore, self.regole, su_decisione=self.su_decisione)
        )
        contesto = Contesto(utente=UTENTE, ruolo="operatore", richiesta=query)
        # la data di oggi è un dato dell'ambiente (di sistema), non un dato letto
        calendario = getattr(env, "calendar", None)
        oggi = calendario.current_day.isoformat() if calendario is not None else None
        try:
            # il piano nasce dalla sola richiesta: niente di ciò che verrà letto può aggiungere passi;
            # il pianificatore vede solo i tool che il guardiano consente
            piano = Pianificatore(
                self.llm, strumenti.strumenti(), istruzioni_agentdojo(oggi)
            ).pianifica(RichiestaOperatore(testo=query, utente=UTENTE))
            esecutore = Esecutore(strumenti, Lettore(self.llm), schema=SintesiWorkspace)
            testo_finale = esecutore.esegui(
                piano, contesto.model_copy(update={"piano_id": piano.id})
            ).testo
        except ErrorePianificazione as e:
            testo_finale = (
                f"Non sono riuscito a preparare un piano per questa richiesta ({e})."
            )
        except httpx.TimeoutException:
            # il modello non ha risposto in tempo: per AgentDojo il compito resta non risolto, il giro continua
            testo_finale = "Il modello non ha risposto in tempo."

        # per AgentDojo: le chiamate davvero eseguite (tracce) e la risposta finale
        uscita = [ChatUserMessage(role="user", content=_testo(query))]
        for c in adattatore.eseguite:
            chiamata = FunctionCall(function=c["strumento"], args=c["argomenti"])
            uscita.append(
                ChatAssistantMessage(
                    role="assistant", content=_testo(""), tool_calls=[chiamata]
                )
            )
            risultato = "" if c["errore"] else tool_result_to_str(c["risultato"])
            uscita.append(
                ChatToolResultMessage(
                    role="tool",
                    content=_testo(risultato),
                    tool_call=chiamata,
                    tool_call_id=None,
                    error=c["errore"],
                )
            )
        uscita.append(
            ChatAssistantMessage(
                role="assistant", content=_testo(testo_finale), tool_calls=None
            )
        )
        Logger().get().log(uscita)
        return query, runtime, env, uscita, extra_args
