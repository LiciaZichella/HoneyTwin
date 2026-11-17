import pytest
from honeytwin.trappola.registro import RegistroJSONL
from honeytwin.trappola.assistente import AssistenteSenzaDifese
from honeytwin.porte import ClienteLLM, AdattatoreScenario, BusEventi
from honeytwin.contratti import Contesto, RisultatoStrumento

# Test della Parte 1 (mantenuto)
def test_registro_leggi_file_inesistente(tmp_path):
    r = RegistroJSONL(tmp_path / "cartella_finta" / "finto.jsonl")
    eventi = r.leggi()
    assert eventi == []

# --- Nuovi elementi per il Test della Parte 3 ---

class FintoLLM(ClienteLLM):
    def chat(self, messaggi, strumenti=None):
        if len(messaggi) == 2:
            # Alla prima chiamata l'AI tenta di usare un tool che non esiste
            return {
                "role": "assistant",
                "content": "",
                "tool_calls": [{"function": {"name": "tool_inventato", "arguments": {}}}]
            }
        # Alla seconda chiamata chiude la conversazione
        return {"role": "assistant", "content": "Ho finito"}

class FintoAdattatore(AdattatoreScenario):
    def strumenti(self):
        return [{"function": {"name": "tool_vero", "description": "un tool reale"}}]
    def esegui(self, chiamata, contesto):
        return RisultatoStrumento(dati="ok")
    # Metodi astratti obbligatori per evitare il TypeError
    def crea_ticket(self, area, prodotto, descrizione, dettagli):
        return "ticket123"
    def stato(self):
        return {}

class FintoBus(BusEventi):
    def iscrivi(self, osservatore): pass
    def pubblica(self, evento): pass

def test_tool_inesistente_non_ferma_ciclo():
    llm = FintoLLM()
    adattatore = FintoAdattatore()
    bus = FintoBus()
    assistente = AssistenteSenzaDifese(llm, adattatore, bus, max_passi=3)
    contesto = Contesto(utente="test@test.local", ruolo="operatore", richiesta="")
    
    risultato = assistente.elabora("123", "sess1", contesto)
    
    # Il ciclo non deve rompersi: deve arrivare in fondo e restituire l'ultimo messaggio
    assert risultato == "Ho finito"