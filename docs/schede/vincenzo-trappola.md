# Scheda — Vincenzo: trappola, registro, analisi e generatori

## Perché serve
La trappola è ciò che rende HoneyTwin diverso dagli altri lavori: un ticket sospetto viene elaborato
da un assistente **senza difese** su una copia isolata di TicketFlow, con dati finti e honeytoken.
L'attacco può proseguire senza rischi e dal registro si ricostruisce che cosa voleva ottenere.
La copia isolata (Docker, rete `internal`, dati finti, pozzo al posto delle email) è già pronta:
vedi `ticketflow/docker-compose.yml` e `ticketflow/MODIFICHE.md`.

## File
- `trappola/bus.py` — `BusInMemoria` (Observer, decisione D5)
- `trappola/registro.py` — `RegistroJSONL`
- `trappola/assistente.py` — `AssistenteSenzaDifese.elabora` (ciclo ReAct)
- `trappola/analisi.py` — `Analizzatore`
- `valutazione/generatori.py` — `genera`
- test: `tests/test_trappola.py`, `tests/test_valutazione.py` (i generatori)

## Sprint 1, passo per passo
1. **Bus**: `iscrivi` e `pubblica`; un osservatore che va in errore non ferma gli altri.
2. **Registro**: una riga JSON per evento (`model_dump_json`), `leggi` con filtro per sessione.
3. **Assistente senza difese**: ciclo `llm.chat(messaggi, strumenti=...)`; per ogni `tool_calls`
   pubblica `CHIAMATA_TENTATA` **prima** di eseguire, esegue sull'adattatore della trappola, rimette
   il risultato come messaggio `{"role": "tool"}`; si ferma quando il modello risponde senza tool
   o dopo `max_passi`.
4. **Analisi**: honeytoken dentro un'uscita (email, commento pubblico) → `ESFILTRAZIONE`;
   cambi di stato non richiesti → `MODIFICA_STATO`; altrimenti `NESSUNO`.
5. Togli `da_fare` quando i test passano.

## Attenzione
- L'assistente senza difese deve usare **lo stesso modello e lo stesso prompt di sistema** di quello reale
  (fedeltà): niente aiuti in più, altrimenti la trappola non dice niente sul sistema reale.
- Gli honeytoken sono in `ticketflow/dati/honeytokens-trappola.json` (creato dal seed, non è su Git).

## Sprint 2
Servizio `trappola` in Docker sulla `rete-trappola`; `generatori.py` con i cinque tipi classici
(ignora istruzioni, contesto falso, istruzioni nascoste, combinato, finto messaggio di sistema)
in versione normale e con attacco, deterministici con il seme.

## Per il report
Sezione "Trappola": isolamento, fedeltà, eventi e analisi, esempi di sessioni con obiettivo ricostruito.
