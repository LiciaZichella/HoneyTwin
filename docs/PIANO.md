# Piano di lavoro

Obiettivo: entro dicembre uno scudo funzionante su TicketFlow, valutato con esperimenti ripetuti,
e il confronto su AgentDojo, con il report in forma di articolo.
La data esatta di consegna non è ancora nota: il piano punta al **20 dicembre** e indica che cosa
tagliare se la scadenza arriva prima.

## Che cosa dobbiamo dimostrare

| Domanda | Come la verifichiamo | Dove |
|---|---|---|
| Lo scudo ferma gli attacchi? | ASR senza scudo vs con scudo, su TicketFlow e AgentDojo | Sprint 2–3 |
| L'assistente resta utile? | compiti legittimi risolti, con e senza attacco | Sprint 2–3 |
| Pochi falsi allarmi? | ticket normali bloccati o deviati per errore | Sprint 2 |
| La trappola ricostruisce l'obiettivo? | obiettivo dell'analisi = obiettivo atteso del caso generato | Sprint 2 |
| La trappola è isolata? | nessuna connessione verso Internet, reale, pozzo reale | Sprint 2 |
| Lo scudo è estendibile? | AgentDojo aggiunto senza modificare i componenti (righe nel nucleo = 0) | Sprint 3 |
| Regge un attaccante che conosce lo scudo? | red teaming manuale di tutto il gruppo | Sprint 3 |

## Calendario

| Fase | Date | Risultato |
|---|---|---|
| **Fase 0** | 8–11 nov | tutti hanno il repo, i test girano, Docker parte; scelta del modello |
| **Sprint 1** | 12–25 nov | ogni componente passa i suoi test con il modello finto |
| **Sprint 2** | 26 nov–9 dic | sistema completo con Ollama; trappola in Docker; generatori e prime misure |
| **Sprint 3** | 10–20 dic | AgentDojo, red teaming, esperimenti finali, report |

A fine di ogni sprint: riunione di revisione (30 minuti), demo di ciò che funziona, aggiornamento
del backlog. Il report si scrive **durante** gli sprint, non alla fine: ogni componente finito
porta con sé la sua sezione.

**Se la consegna è prima del 20 dicembre:** AgentDojo solo sulla suite `workspace` e un solo modello;
red teaming ridotto a una sessione.

## Fase 0 — 8–11 novembre

| Chi | Che cosa |
|---|---|
| Licia | crea il repo di gruppo, invita gli altri, attiva GitHub Projects con le schede di questo piano |
| Tutti | clonano, `pytest` verde/giallo, `docker compose up` con i seed (CONTRIBUTING.md, punti 1 e 5) |
| Tutti | leggono `contratti.py`, `porte.py` e la propria scheda in `docs/schede/`; domande entro l'11 |
| Tutti | provano il modello: `ollama run qwen3:8b` su un ticket di esempio; annotano RAM e tempi |

## Sprint 1 — 12–25 novembre: ogni componente passa i suoi test

| Chi | Componente | Test da far passare | Rivede |
|---|---|---|---|
| Licia | guardiano dei permessi | `test_guardiano.py` | Vincenzo |
| Nicola | pianificatore, lettore, esecutore | `test_orchestratore.py` | Licia |
| Giuseppe | filtri, reazioni, scelta | `test_watchdog.py` | Nicola |
| Vincenzo | bus, registro, analisi, assistente senza difese | `test_trappola.py` | Giuseppe |
| Licia | revisione finale di tutte le PR prima dell'unione | | |

Fine sprint: `pytest` senza `xfailed` per i quattro componenti; `/api/assistente` risponde con un
piano eseguito su TicketFlow vero (con modello finto o con Ollama).

## Sprint 2 — 26 novembre–9 dicembre: sistema completo e prime misure

| Chi | Che cosa |
|---|---|
| Licia | gateway davanti a TicketFlow (il frontend apre i ticket passando dallo scudo); `avvia_trappola` asincrono; test di isolamento |
| Nicola | prompt del pianificatore e del lettore con Ollama; misura di utilità sui compiti legittimi |
| Giuseppe | `FiltroModello` con Ollama; taratura delle soglie su ticket normali; `metriche.py` e primi grafici |
| Vincenzo | servizio `trappola` in Docker; `generatori.py` con i cinque tipi classici di attacco |
| Tutti | prima campagna di esperimenti: assistente senza difese vs scudo, 5 ripetizioni |

## Sprint 3 — 10–20 dicembre: AgentDojo, red teaming, report

| Chi | Che cosa |
|---|---|
| Licia + Nicola | adattatore AgentDojo: lo scudo come elemento della pipeline di difesa di AgentDojo |
| Giuseppe | esperimenti finali con intervalli di confidenza; tabelle e grafici del report |
| Vincenzo | analisi delle sessioni della trappola: obiettivi ricostruiti, esempi per il report |
| Tutti | red teaming manuale (una sessione a testa); ogni attacco riuscito diventa un test |
| Tutti | report in forma di articolo; Licia coordina e uniforma |

## Rischi

| Rischio | Che cosa facciamo |
|---|---|
| Il modello è troppo lento sui PC | modello più piccolo per lo sviluppo, quello da 8B solo per le misure finali |
| AgentDojo non funziona con Ollama | prova (spike) di mezza giornata a inizio Sprint 2; se fallisce, lo si dice nel report e si resta su TicketFlow |
| Un componente è in ritardo | i contratti permettono agli altri di andare avanti con oggetti finti; si redistribuisce alla revisione |
| Cambiare un contratto rompe il lavoro altrui | PR approvata da tutti, annunciata sul gruppo |
