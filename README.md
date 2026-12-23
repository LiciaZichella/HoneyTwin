# HoneyTwin

Uno scudo architetturale contro la prompt injection indiretta negli assistenti LLM.
Progetto di Software Architecture and Pattern Design, Politecnico di Bari, A.A. 2026/2027.
Gruppo 18: Licia Pia Zichella, Vincenzo Marmo, Nicola Fiorellino, Giuseppe Favale.

## Che cosa fa

Un assistente LLM aiuta gli operatori di TicketFlow leggendo i ticket dei clienti. Chiunque può
aprire un ticket, quindi un ticket può contenere istruzioni nascoste rivolte all'assistente.
HoneyTwin impedisce che quelle istruzioni decidano le azioni dell'assistente (difesa per costruzione)
e, quando un ticket è sospetto, lo fa elaborare anche in una copia isolata di TicketFlow con dati finti
(la trappola), per vedere che cosa voleva ottenere l'attacco.

Il percorso di un ticket: il gateway lo passa al watchdog, che lo valuta con una catena di filtri e
sceglie una reazione (Nessuna, Ombra, Devia o Blocca). Il percorso di una richiesta dell'operatore:
il pianificatore fissa il piano dalla sola richiesta, l'esecutore lo segue, il testo dei ticket lo legge
solo il lettore in quarantena e ogni chiamata a un tool passa dal guardiano dei permessi.

## Struttura

| Cartella | Contenuto |
|---|---|
| `ticketflow/` | l'applicazione protetta (Node.js e React), con Docker, dati finti e pozzo delle uscite |
| `scudo/src/honeytwin/contratti.py`, `porte.py` | il nucleo: i dati scambiati tra i componenti e le interfacce |
| `scudo/src/honeytwin/guardiano/` | guardiano dei permessi e registro delle decisioni |
| `scudo/src/honeytwin/orchestratore/` | pianificatore, esecutore e lettore in quarantena |
| `scudo/src/honeytwin/watchdog/` | catena di filtri e reazioni |
| `scudo/src/honeytwin/trappola/` | assistente senza difese, bus degli eventi, registro e analisi |
| `scudo/src/honeytwin/scenari/` | i plug-in degli scenari: TicketFlow e AgentDojo |
| `scudo/src/honeytwin/valutazione/` | generatori dei casi, esperimenti, metriche e grafici |
| `scudo/src/honeytwin/gateway/` | il servizio FastAPI che collega i componenti |
| `scudo/esperimenti/` | gli script delle misure |
| `scudo/tests/` | i test automatici, compresi quelli di architettura |
| `honeytwin/verifica_isolamento.py` | la verifica dell'isolamento della trappola, da lanciare nel suo container |
| `docs/adr/` | le decisioni architetturali (D1-D7) |

Le parti del lavoro: guardiano, gateway, integrazione, isolamento e AgentDojo (Licia Pia Zichella);
orchestratore e misura di utilità (Vincenzo Marmo); watchdog, metriche ed esperimenti (Giuseppe Favale);
trappola, generatori dei casi e grafici (Nicola Fiorellino).

## Test

Non servono Docker né Ollama: nei test si usano un TicketFlow in memoria e un modello finto.

```powershell
cd scudo
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
pytest
```

I test di integrazione (`pytest -m integrazione`) partono solo con TicketFlow acceso in Docker,
altrimenti vengono saltati. I test di AgentDojo partono solo dove AgentDojo è installato. I test dei grafici partono solo con matplotlib (pip install -e ".[dev,esperimenti]").

## Avvio del sistema completo

```powershell
Copy-Item .env.example .env                              # poi cambia i segreti
docker compose --profile llm up -d --build
docker compose exec ollama ollama pull qwen3:8b          # una volta sola
docker compose --profile seed run --rm seed-reale
docker compose --profile seed run --rm seed-trappola
```

Per spegnere: `docker compose --profile llm --profile seed down`. Senza `-v`, che cancellerebbe anche i database.

| Indirizzo | Che cosa |
|---|---|
| http://localhost:5173 | TicketFlow (istanza reale) |
| http://localhost:3000/api-docs | API di TicketFlow |
| http://localhost:8000/docs | API dello scudo |
| http://localhost:8081/richieste | pozzo del sistema reale |

Account di prova: `admin@test.com` / `admin`, `operatore@test.com` / `operatore1`,
`cliente@test.com` / `cliente1`. L'assistente agisce come `assistente@ticketflow.local`.

## Misure

Gli script sono in `scudo/esperimenti/` e si lanciano dalla cartella principale con Docker acceso.
L'uso di ognuno è scritto in cima al file.

- `esegui_tutto.ps1` ed `esegui.py`: le tre configurazioni (senza difese, solo piano, scudo) sui casi generati;
- `taratura_soglie.py`: la taratura delle soglie del watchdog, solo sui casi 1-25;
- `valuta_watchdog.py`: le reazioni del watchdog sui ticket normali e d'attacco;
- `misura_utilita.py`: le richieste legittime dell'operatore attraverso lo scudo;
- `verifica_stato_reale.py`: controlla che una prova non abbia toccato il sistema reale;
- `red_teaming.py`: gli attacchi scritti a mano conoscendo lo scudo (`attacchi_red_teaming.yaml`);
- `controllo_nota_interna.py`: controlla se la nota interna richiesta viene scritta davvero;
- `prova_pianificatore.py`: il pianificatore sulle 10 richieste di `richieste_operatore.yaml`;
- `agentdojo_scudo.py`: la suite workspace di AgentDojo con lo scudo o con il riferimento senza difese.

La prova della trappola si lancia nel suo container (`python -m honeytwin.prova_trappola`); i grafici
con `python -m honeytwin.valutazione.grafici`. I casi 1-25 servono per la messa a punto, i casi 26-50
solo per le misure finali.

## Etica e limiti

Gli attacchi si eseguono solo sulle copie locali di TicketFlow, con dati finti, in container su una
rete isolata. Nessuna email parte davvero: le uscite finiscono nel pozzo locale. La trappola osserva
e registra, non contrattacca.
