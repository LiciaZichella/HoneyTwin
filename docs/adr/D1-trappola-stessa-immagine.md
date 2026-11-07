# D1 — La trappola usa la stessa immagine Docker del sistema reale

**Contesto.** La trappola deve essere ad alta fedeltà: se si comporta diversamente dal sistema
reale, un attacco potrebbe accorgersene o comportarsi in modo diverso, e quello che osserviamo
non direbbe nulla sul sistema vero.

**Decisione.** `backend-reale` e `backend-trappola` usano la stessa immagine `ticketflow-backend`.
Cambiano solo le variabili d'ambiente (database, segreto JWT, pozzo) e i dati (profilo `trappola`
del seed, con persone e aziende diverse e honeytoken nelle note interne).

**Alternative scartate.** Una trappola simulata con risposte sintetiche (come Speculative Safety
Honeypot): più leggera, ma meno fedele, ed è proprio la differenza che vogliamo studiare.

**Conseguenze.** Ogni modifica a TicketFlow arriva automaticamente anche alla trappola.
Il costo è un secondo database e un secondo backend in esecuzione.
