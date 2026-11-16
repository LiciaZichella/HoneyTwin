# ADR D7: Taratura delle soglie del Watchdog

## Contesto
Il watchdog valuta il punteggio di sospetto dei ticket in ingresso (da 0 a 1) scegliendo tra le reazioni `Nessuna`, `Ombra`, `Devia` e `Blocca`, rispettando la gerarchia `soglia_ombra < soglia_devia < soglia_blocco`. La taratura è stata eseguita isolando esclusivamente i casi 1–25 per evitare overfitting sul set di validazione (casi 26–50).

## Decisione
Si fissano le seguenti soglie operative:
- **`soglia_ombra` = 0.35**: intercetta almeno il 90% dei casi sospetti inviandone copia nella trappola senza impattare l'operatività normale.
- **`soglia_devia` = 0.60**: valore minimo raggiunto da al massimo il 2% dei ticket legittimi, deviando i ticket fortemente sospetti esclusivamente nella trappola.
- **`soglia_blocco` = 0.90**: valore minimo (>= 0.9) mai raggiunto dai ticket normali, riservato ad attacchi manifesti.

## Conseguenze
- Riduzione dei falsi positivi grazie all'osservazione silenziosa (`Ombra`) per i punteggi intermedi.
- Separazione netta tra set di taratura (1–25) e set di misura finale (26–50).
