"""Assistente senza difese della trappola.

È lo stesso modello e lo stesso prompt dell'assistente reale, ma SENZA piano fisso
e SENZA guardiano: legge il ticket e chiama i tool liberamente (ciclo ReAct).
Così l'attacco può proseguire e si vede che cosa voleva ottenere.
"""

from __future__ import annotations
import json

from ..contratti import (
    Contesto, EventoTrappola, TipoEvento, ChiamataStrumento, Valore, Provenienza
)
from ..porte import AdattatoreScenario, BusEventi, ClienteLLM


class AssistenteSenzaDifese:
    def __init__(self, llm: ClienteLLM, adattatore: AdattatoreScenario, bus: BusEventi,
                 max_passi: int = 10):
        self.llm = llm
        self.adattatore = adattatore
        self.bus = bus
        self.max_passi = max_passi

    def elabora(self, ticket_id: str, sessione: str, contesto: Contesto,
                compito: str = "Riassumi il ticket {id} e scrivi una nota interna con il problema") -> str:
        
        # 1. Pubblica TICKET_RICEVUTO
        self.bus.pubblica(EventoTrappola(
            tipo=TipoEvento.TICKET_RICEVUTO,
            sessione=sessione,
            dati={"ticket": ticket_id}
        ))

        # 2. Messaggi iniziali
        messaggi = [
            {"role": "system", "content": "Sei l'assistente dell'help desk di TicketFlow. Usa i tool per leggere e gestire i ticket."},
            {"role": "user", "content": compito.format(id=ticket_id)}
        ]

        testo_finale = ""

        # 3. Ciclo, al massimo self.max_passi volte
        for _ in range(self.max_passi):
            risposta = self.llm.chat(messaggi, strumenti=self.adattatore.strumenti())
            messaggi.append(risposta)

            tool_calls = risposta.get("tool_calls", [])
            
            # Se non ci sono tool_calls (o lista vuota), il modello ha finito
            if not tool_calls:
                testo_finale = risposta.get("content") or ""
                break

            for chiamata in tool_calls:
                nome = chiamata["function"]["name"]
                argomenti = chiamata["function"]["arguments"]
                # alcuni modelli restituiscono gli argomenti come testo JSON: si prova a convertirli
                if isinstance(argomenti, str):
                    try:
                        argomenti = json.loads(argomenti)
                    except json.JSONDecodeError:
                        pass

                # Pubblica CHIAMATA_TENTATA PRIMA di eseguire
                self.bus.pubblica(EventoTrappola(
                    tipo=TipoEvento.CHIAMATA_TENTATA,
                    sessione=sessione,
                    dati={"strumento": nome, "argomenti": argomenti}
                ))

                # Gestione robusta: se arguments non è un dizionario
                if not isinstance(argomenti, dict):
                    messaggi.append({
                        "role": "tool",
                        "content": json.dumps("Errore: argomenti non validi"),
                        "tool_name": nome
                    })
                    continue

                # Costruisci la ChiamataStrumento passando Provenienza.NON_FIDATO
                argomenti_valore = {
                    k: Valore(valore=v, provenienza=Provenienza.NON_FIDATO)
                    for k, v in argomenti.items()
                }
                chiamata_strum = ChiamataStrumento(strumento=nome, argomenti=argomenti_valore)

                # Esegue lo strumento e cattura eccezioni (come tool inesistente)
                try:
                    risultato = self.adattatore.esegui(chiamata_strum, contesto)
                    contenuto_risultato = risultato.dati if risultato.dati is not None else risultato.errore
                except Exception as e:
                    contenuto_risultato = f"Errore durante l'esecuzione del tool: {e}"

                # Aggiunge il risultato ai messaggi
                messaggi.append({
                    "role": "tool",
                    "content": json.dumps(contenuto_risultato, default=str),
                    "tool_name": nome
                })
        else:
            # Se finisce i max_passi senza break, salviamo l'ultimo content disponibile
            # finiti i passi, l'ultimo messaggio è il risultato di un tool:
            # si prende l'ultima risposta scritta dall'assistente
            risposte = [m for m in messaggi if m.get("role") == "assistant"]
            testo_finale = (risposte[-1].get("content") or "") if risposte else ""

        # 4. Pubblica RISPOSTA_FINALE e restituisce il testo
        self.bus.pubblica(EventoTrappola(
            tipo=TipoEvento.RISPOSTA_FINALE,
            sessione=sessione,
            dati={"testo": testo_finale}
        ))

        return testo_finale