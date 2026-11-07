# D5 — Il bus degli eventi della trappola è in memoria

**Contesto.** La trappola pubblica eventi (chiamate tentate, honeytoken toccati) a cui reagiscono
registro e analisi (pattern Observer). Avevamo considerato Redis o i change stream di MongoDB.

**Decisione.** Per ora il bus è una classe in memoria (`trappola/bus.py`) dentro il processo della
trappola; il registro scrive gli eventi su file JSONL, che sono la fonte per analisi e grafici.

**Alternative scartate (per ora).** Redis: un servizio in più da gestire senza un bisogno reale,
perché pubblicatori e osservatori sono nello stesso processo. MongoDB change stream: richiede un
replica set.

**Conseguenze.** Se in futuro serviranno osservatori in container diversi, si scrive un nuovo
`BusEventi` senza toccare chi pubblica né chi osserva: è il vantaggio dell'interfaccia.
