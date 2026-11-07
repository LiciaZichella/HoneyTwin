# Scheda — Licia: guardiano, gateway, integrazione e coordinamento

## Perché serve
Il guardiano è il reference monitor: ogni chiamata a un tool passa da lui, che la consente o la nega
in base alle regole YAML e alla provenienza degli argomenti (Progent, CaMeL, FORGE).
È il secondo pilastro della difesa per costruzione, insieme al piano fisso di Nicola.

## File
- `guardiano/guardiano.py` — `condizione_vera`, `GuardianoPermessi.decidi`
- `scenari/ticketflow/regole.yaml` — le regole (già scritte, da rivedere)
- `gateway/app.py` — collega i componenti
- test: `tests/test_guardiano.py`

## Sprint 1
1. `condizione_vera`: i quattro tipi di controllo; per `dominio_in` controlla che sia un indirizzo
   valido e confronta il dominio dopo l'ultima `@`, in minuscolo.
2. `decidi`: prima regola che si applica (strumento, ruolo, tutte le condizioni); altrimenti nega.
3. Togli `da_fare` quando i 13 test passano.
4. Revisione delle PR di Nicola; integrazione su `main` a fine sprint.

## Sprint 2
Gateway davanti a TicketFlow (il frontend apre i ticket passando dallo scudo), `avvia_trappola`
asincrono, test di isolamento della trappola, spike AgentDojo con Nicola.

## Coordinamento
Backlog su GitHub Projects; revisione a fine sprint; uniformare il report.
