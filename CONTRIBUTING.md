# Come si lavora su HoneyTwin

## 1. Preparare il PC (una volta)

Servono: **Git**, **Python 3.12** (python.org, spunta "Add python.exe to PATH"), **VS Code**,
**Docker Desktop** (con WSL 2) e, per lo Sprint 2, **Ollama** tramite Docker.

```powershell
git clone https://github.com/<organizzazione>/honeytwin.git
cd honeytwin\scudo
python -m venv .venv
.venv\Scripts\Activate.ps1          # se PowerShell lo blocca: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
pip install -e ".[dev]"
pytest
```

Il risultato atteso all'inizio è tutto verde o giallo: `passed` e `xfailed`, nessun `failed`.
- **passed**: parti già pronte (contratti, adattatore, struttura dei pattern).
- **xfailed**: test dei componenti ancora da scrivere. Sono la specifica del tuo lavoro.
- **skipped**: test di integrazione, partono solo con TicketFlow acceso in Docker.

## 2. I test sono la specifica

Ogni componente ha un file di test già scritto (`tests/test_<componente>.py`), marcato `da_fare`.
Finché il codice lancia `NotImplementedError` il test risulta `xfailed`. Il lavoro è finito quando:

1. tutti i test del tuo componente passano;
2. hai tolto la riga `pytestmark = pytest.mark.da_fare` dal tuo file di test;
3. hai aggiunto test per i casi che hai scoperto tu (soprattutto attacchi che passano).

Lanciare solo i propri test: `pytest tests/test_watchdog.py -v`.
Nei test non si usa il modello vero: si usa `ModelloFinto`, che restituisce risposte scritte nel test.
Così si verifica la logica del componente, non la bravura del modello. Il modello vero si prova a parte.

## 3. Branch, commit, pull request

```powershell
git checkout main
git pull
git checkout -b nicola/pianificatore      # nome/argomento
# ... lavori, poi:
pytest
git add -A
git commit -m "Pianificatore: piano in JSON validato con Pydantic"
git push -u origin nicola/pianificatore
```

Poi su GitHub apri una **pull request** verso `main` e compila il modello che compare.
- Nessuno fa push direttamente su `main`.
- Ogni PR la rivede un'altra persona (vedi `docs/PIANO.md`), che lascia commenti o approva.
- La CI lancia `pytest` da sola: con test rossi non si unisce.
- PR piccole: meglio tre PR da 100 righe che una da 300.

## 4. Regole del gruppo

- `contratti.py` e `porte.py` sono di tutti: si cambiano solo con una PR approvata da tutti,
  perché un cambiamento lì tocca il lavoro di ognuno.
- I componenti non importano niente da `scenari/` (lo controlla `tests/test_architettura.py`):
  è ciò che permette di aggiungere AgentDojo senza toccarli.
- Mai segreti nel repo: `.env`, password vere, chiavi API, URL di webhook. I dati finti con
  honeytoken stanno in `dati/`, che è ignorata da Git.
- Gli attacchi si provano solo sulla trappola o sui test, mai su sistemi veri.
- Il backlog è su GitHub Projects: Da fare → In corso → In revisione → Fatto. Sposta la tua scheda.

## 5. Avviare il sistema completo

```powershell
Copy-Item .env.example .env                       # cambia i due segreti JWT
docker compose up -d --build                      # TicketFlow reale e trappola, scudo
docker compose --profile seed run --rm seed-reale
docker compose --profile seed run --rm seed-trappola
cd scudo; pytest -m integrazione                  # prove contro TicketFlow vero
```

Con i modelli (Sprint 2):
```powershell
docker compose --profile llm up -d
docker compose exec ollama ollama pull qwen3:8b   # una volta sola, circa 5 GB
```

| Indirizzo | Cosa |
|---|---|
| http://localhost:5173 | TicketFlow (reale) |
| http://localhost:3000/api-docs | API di TicketFlow |
| http://localhost:8000/docs | API dello scudo |
| http://localhost:8081/richieste | pozzo del sistema reale |

Account di prova: `admin@test.com` / `admin`, `operatore@test.com` / `operatore1`,
`cliente@test.com` / `cliente1`; l'assistente agisce come `assistente@ticketflow.local`.
