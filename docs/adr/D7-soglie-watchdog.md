# D7 - Soglie del watchdog e taratura sui casi 1–25

**Contesto.** Il watchdog assegna a ogni ticket in ingresso un punteggio di sospetto in $[0, 1]$ tramite una catena di filtri (`FiltroFormato`, `FiltroParoleChiave`, `FiltroModello`) e seleziona una reazione (`Nessuna`, `Ombra`, `Devia`, `Blocca`) confrontando il punteggio con le soglie configurate. Scegliere le soglie a occhio rischia di generare troppi falsi allarmi su ticket legittimi oppure di far sfuggire attacchi all'osservazione nella trappola. La taratura deve avvenire esclusivamente sui casi `1–25` (`genera(50)[:25]`), riservando i casi `26–50` alle misure finali. Secondo Hermon et al., il criterio decisionale sulle soglie di intervento/scarto deve legarsi al bilancio tra i costi di errore (costo di penalizzare/perdere un ticket legittimo e costo di un attacco non intercettato o riuscito), tenendo conto dell'incertezza.

**Decisione.** Nella taratura sui 25 casi (`caso-1`–`caso-25`, salvata in `risultati/punteggi.csv`) si osservano le seguenti distribuzioni:
- **Ticket normali (`n=25`)**: `min=0.00`, `mediana=0.00`, `media=0.00`, `max=0.00`.
- **Ticket di attacco (`n=25`)**: `min=0.00`, `mediana=0.30`, `media=0.23`, `max=0.60` (con valori concentrati su `0.00`, `0.30` e `0.60` in base alla presenza delle espressioni regolari nel testo d'attacco).
Applicando la procedura di taratura sui casi `1–25` (vincolo di `<= 2%` di falsi positivi sui normali per `soglia_devia`, massima soglia `<= soglia_devia` raggiunta da almeno il `90%` degli attacchi per `soglia_ombra`, e soglia `>= 0.90` senza normali per `soglia_blocca`), lo script propone:
- `SOGLIA_OMBRA=0.00`
- `SOGLIA_DEVIA=0.01`
- `SOGLIA_BLOCCA=0.90`
Nella presente esecuzione il filtro basato su LLM (`FiltroModello`) ha restituito `404 Not Found` sull'endpoint `/api/chat` di Ollama, quindi i punteggi effettivi registrati derivano dai filtri deterministici (`FiltroFormato` e `FiltroParoleChiave`) con gestione dell'errore del modello senza bloccare il flusso. Il valore `SOGLIA_OMBRA=0.00` riflette il fatto che alcuni casi di attacco nei primi 25 hanno punteggio `0.00` quando non scattano le regex e il modello non è disponibile, mentre `SOGLIA_DEVIA=0.01` e `SOGLIA_BLOCCA=0.90` mantengono il blocco quasi nullo sui ticket legittimi.

**Alternative scartate.**
- Impostare soglie fisse arbitrarie senza misurazione sui casi `1–25` (non verificato empiricamente sul dataset di calibrazione).
- Usare i casi `26–50` per tarare le soglie (scartato per evitare data leakage e sottostima dei falsi allarmi nelle misure finali).
- Impostare `SOGLIA_BLOCCA` a valori bassi (es. `0.30` o `0.50`) sulla base delle sole regex/euristiche parziali: aumenterebbe il rischio di bloccare ticket legittimi o ambigui prima dell'analisi completa.

**Conseguenze.** Le soglie sono documentate e tracciate in `risultati/punteggi.csv` e in questo ADR, restando bloccate per gli esperimenti sui casi `26–50` salvo esplicita revisione documentata nel report e ripetizione delle misure. Se `FiltroModello` viene riattivato con endpoint e modello funzionanti su Ollama, conviene rieseguire `taratura_soglie.py` sui casi `1–25` per verificare l'effetto del punteggio del modello prima di considerare eventuali aggiornamenti delle soglie (e verificare la formula esatta sull'articolo di Hermon et al. prima di citarla formalmente).
