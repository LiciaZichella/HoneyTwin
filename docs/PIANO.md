# Piano di lavoro

Obiettivo: entro dicembre uno scudo funzionante su TicketFlow, valutato con esperimenti ripetuti,
il confronto su AgentDojo e il report in forma di articolo.

## Organizzazione

Il lavoro è diviso in quattro parti e **ognuno ne sceglie una**. Ognuno ha **un mese** per completarla tutta,
dall'inizio alla fine, seguendo la scheda della parte: che cosa fare, in che ordine, come verificarlo e che cosa
scrivere nel report.

| Periodo | Che cosa succede |
|---|---|
| **10 novembre – 10 dicembre** | lavoro individuale: ognuno completa la sua parte |
| **10 – 20 dicembre** | integrazione finale, esperimenti completi, red teaming insieme, report |

| Parte | Che cosa comprende |
|---|---|
| Guardiano e collegamenti | guardiano dei permessi, gateway, TicketFlow che passa dallo scudo, pannello dell'assistente, isolamento |
| Orchestratore | pianificatore, lettore, esecutore, prompt, misura di utilità |
| Watchdog e misure | filtri, reazioni, soglie, metriche, esperimenti, grafici |
| Trappola | assistente senza difese, bus, registro, analisi, servizio Docker, generatori di traffico |

Il coordinamento (unioni su `main`, versioni, report) e AgentDojo restano a chi coordina il gruppo.

Si può lavorare in parallelo senza aspettare gli altri perché i componenti comunicano solo attraverso
`contratti.py` e `porte.py`, e nei test si usano un TicketFlow finto e un modello finto.
Il lavoro si unisce su `main` con una pull request appena è pronto, non tutto alla fine.

## Che cosa dobbiamo dimostrare

| Domanda | Come la verifichiamo | Parte che prepara la misura |
|---|---|---|
| Lo scudo ferma gli attacchi? | ASR: senza difese, solo piano fisso, scudo completo | watchdog e misure (casi dalla trappola) |
| L'assistente resta utile? | compiti legittimi risolti, con e senza attacco | orchestratore, watchdog e misure |
| Pochi falsi allarmi? | ticket normali bloccati o deviati per errore | watchdog e misure |
| La trappola ricostruisce l'obiettivo? | obiettivo dell'analisi = obiettivo atteso del caso | trappola |
| La trappola è isolata? | nessuna connessione verso Internet o verso il sistema reale | guardiano e collegamenti |
| Lo scudo è estendibile? | AgentDojo aggiunto senza modificare i componenti | coordinamento |
| Regge un attaccante che conosce lo scudo? | red teaming manuale | tutti (10–20 dicembre) |

## 10 – 20 dicembre, tutti insieme

1. Unione su `main` di tutto ciò che manca; tag `v0.9.0`.
2. Esperimenti completi con `esperimenti/esegui.py` (5 ripetizioni per configurazione).
3. Red teaming: ognuno scrive almeno 5 attacchi pensati per aggirare lo scudo che conosce.
   Ogni attacco riuscito diventa un caso in più nei generatori e un test.
4. Report: ognuno scrive le sezioni della sua parte; poi si unisce e si uniforma il testo.
5. Tag `v1.0.0` sulla versione consegnata.

## Rischi

| Rischio | Che cosa facciamo |
|---|---|
| Il modello è troppo lento sui PC | modello piccolo (`qwen3:4b`) per sviluppare, quello da 8B solo per le misure finali |
| AgentDojo non funziona con il modello locale | lo si scrive nel report e la valutazione resta su TicketFlow |
| Qualcuno è in ritardo | lo dice sul gruppo appena se ne accorge; si redistribuisce il lavoro |
| Serve cambiare un contratto | pull request approvata da tutti, annunciata sul gruppo |