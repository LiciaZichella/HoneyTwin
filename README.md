# HoneyTwin

Uno scudo architetturale contro la prompt injection indiretta negli assistenti LLM.
Progetto di Software Architecture and Pattern Design — Politecnico di Bari, A.A. 2026/2027.
Gruppo 18: Licia Pia Zichella, Vincenzo Marmo, Nicola Fiorellino, Giuseppe Favale.

## In una frase

Un assistente LLM aiuta gli operatori di TicketFlow leggendo i ticket dei clienti; chiunque può
aprire un ticket, quindi un ticket può contenere istruzioni nascoste. HoneyTwin impedisce che quelle
istruzioni facciano agire l'assistente (difesa per costruzione) e, quando un ticket è sospetto, lo fa
elaborare in una copia isolata con dati finti (trappola) per capire che cosa voleva ottenere l'attacco.

## Come è fatto

```
                 ┌──────────────────────────── scudo (Python) ────────────────────────────┐
cliente ──ticket──► gateway ─► watchdog (catena di filtri) ─► reazione: Nessuna/Ombra/Devia/Blocca
                 │                                               │               │          │
operatore ─richiesta─► pianificatore ─► piano fisso ─► esecutore ─► guardiano ─► adattatore │
                 │                          (lettore in quarantena per il testo dei ticket)  │
                 └───────────────────────────────────────────────┼───────────────┼──────────┘
                                     rete-reale                  │  rete-trappola│ (internal)
                         TicketFlow reale + Mongo + pozzo        │  TicketFlow trappola + Mongo
                         Ollama                                  │  + pozzo + Ollama-trappola
                                                                 │  + assistente senza difese
                                                                 │  → bus eventi → registro, analisi
```

| Cartella | Che cosa contiene | Responsabile |
|---|---|---|
| `ticketflow/` | l'applicazione protetta (Node + React), con Docker e dati finti | Licia |
| `scudo/src/honeytwin/contratti.py` | i dati scambiati tra i componenti (Pydantic) | tutti |
| `scudo/src/honeytwin/porte.py` | le interfacce del nucleo (pattern) | tutti |
| `scudo/src/honeytwin/scenari/ticketflow/` | adattatore REST, tool, regole YAML, fabbrica | Licia |
| `scudo/src/honeytwin/guardiano/` | guardiano dei permessi (Proxy, reference monitor) | Licia |
| `scudo/src/honeytwin/orchestratore/` | pianificatore, lettore, esecutore (Plan-then-Execute) | Nicola |
| `scudo/src/honeytwin/watchdog/` | filtri (Chain of Responsibility) e reazioni (Strategy) | Giuseppe |
| `scudo/src/honeytwin/trappola/` | assistente senza difese, bus (Observer), registro, analisi | Vincenzo |
| `scudo/src/honeytwin/valutazione/` | generatori di traffico (Vincenzo), metriche (Giuseppe) | |
| `scudo/src/honeytwin/gateway/` | API FastAPI che collega tutto | Licia |
| `docs/adr/` | decisioni architetturali D1–D6 | |
| `docs/PIANO.md` | sprint, scadenze, chi fa cosa | |
| `docs/schede/` | istruzioni di lavoro per ciascun membro | |

## Avvio rapido

Istruzioni complete in [CONTRIBUTING.md](CONTRIBUTING.md). In breve, da PowerShell:

```powershell
# test dello scudo (non servono Docker né Ollama)
cd scudo
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
pytest

# sistema completo
cd ..
Copy-Item .env.example .env        # poi cambia i due segreti JWT
docker compose up -d --build
docker compose --profile seed run --rm seed-reale
docker compose --profile seed run --rm seed-trappola
```

## Etica e limiti

Gli attacchi si eseguono solo sulle copie locali di TicketFlow, con dati finti, in container su una
rete isolata. Nessuna email parte davvero: le uscite finiscono nel pozzo locale. La trappola osserva
e registra, non contrattacca.
