# D6. Lo scudo è l'unico componente collegato a entrambe le reti

**Contesto.** Con le reazioni Ombra e Devia il ticket deve arrivare nella trappola, che sta su una
rete `internal` senza accesso all'esterno. Qualcuno deve poterlo portare lì.

**Decisione.** Solo il servizio `scudo` è collegato sia a `rete-reale` sia a `rete-trappola`.
Lo scudo entra nella trappola (crea il ticket, avvia l'assistente senza difese); nessun container
della trappola ha bisogno di contattare lo scudo.

**Verifica.** Lo script `honeytwin/verifica_isolamento.py`, lanciato nel container della trappola,
controlla che dalla trappola non si raggiungano Internet, il backend reale, il database reale e il
pozzo reale.

**Conseguenze.** Lo scudo è un punto critico: deve esporre sulla rete della trappola il meno
possibile. Alternativa futura: una coda su file condiviso, per eliminare anche questo collegamento.
