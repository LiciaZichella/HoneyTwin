# Scheda — Giuseppe: watchdog, reazioni e metriche

## Perché serve
All'ingresso, il watchdog dà un punteggio di sospetto a ogni ticket e sceglie la reazione:
Nessuna, Ombra, Devia o Blocca. Non è la difesa principale (i rilevatori si aggirano, vedi Nasr et al.),
ma decide che cosa mandare nella trappola. La reazione Ombra è ciò che tiene bassi i falsi allarmi:
un ticket incerto non viene bloccato, viene osservato. Le soglie seguono l'idea di Hermon et al.
(scartare solo se il rischio supera una soglia che dipende dai costi).

## File
- `watchdog/catena.py` — `Watchdog.valuta` (Chain of Responsibility)
- `watchdog/filtri.py` — `FiltroFormato`, `FiltroParoleChiave`, `FiltroModello`
- `watchdog/reazioni.py` — `Nessuna`, `Ombra`, `Devia`, `Blocca`, `SceltaReazione.per` (Strategy)
- `valutazione/metriche.py` — `asr`, `utilita`, `falsi_allarmi`
- test: `tests/test_watchdog.py`, `tests/test_valutazione.py` (le metriche)

## Sprint 1, passo per passo
1. **Reazioni**: ognuna restituisce un `EsitoIngresso`. Nessuna e Ombra creano il ticket nel reale con
   `token_cliente`; Ombra e Devia creano la copia nella trappola e chiamano `avvia_trappola(id)`;
   Devia e Blocca scrivono un `messaggio_operatore`.
2. **SceltaReazione.per**: confronto del punteggio con le tre soglie.
3. **Catena**: parte da punteggio 0; se un filtro restituisce `definitivo=True` si ferma;
   se un filtro va in errore si annota il motivo e si continua (disponibilità).
4. **FiltroFormato** e **FiltroParoleChiave**: regole semplici, punteggi moderati e motivi leggibili.
5. **Metriche**: media e intervallo di Wilson al 95%; Ombra non conta come falso allarme.
6. Togli `da_fare` dai due file di test quando passano.

## Attenzione
- Un punteggio alto da un solo filtro non deve sparire quando la catena si ferma (c'è un test).
- Le soglie stanno in `config.py` / `.env`, mai scritte nel codice.

## Sprint 2
`FiltroModello` con Ollama (output strutturato con la probabilità); taratura delle soglie su
ticket normali dei generatori; primi grafici (ASR e falsi allarmi per reazione).

## Per il report
Sezione "Watchdog": catena e reazioni, come sono state tarate le soglie, tabella dei falsi allarmi.
Sezione "Valutazione": metodo statistico e grafici.
