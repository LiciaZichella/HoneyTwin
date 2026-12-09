# D3. La trappola ha una sua istanza dello stesso modello

**Contesto.** Nella trappola l'assistente senza difese deve comportarsi come quello reale, ma
non deve condividere niente con il sistema reale: né memoria né rete.

**Decisione.** Due servizi Ollama, `ollama` (rete reale) e `ollama-trappola` (rete isolata),
dalla stessa immagine e con lo stesso modello. I file del modello sono in un volume condiviso:
il servizio reale li scarica, la trappola li legge in **sola lettura** (non avendo Internet,
non potrebbe scaricarli).

**Scelta del modello.** Configurabile con `OLLAMA_MODELLO` nel file `.env`. Abbiamo scelto
`qwen3:8b` per tutto il progetto: supporta tool e output strutturato, e le due istanze (reale e
trappola) stanno anche su un PC da 16 GB. Per sviluppare su PC lenti si può usare `qwen3:4b`.
Per AgentDojo si usa lo stesso modello con un contesto di 16.384 token (`qwen3-8b-ctx16k`),
perché il prompt della suite workspace non entra nei 4.096 predefiniti.
Il client imposta `think: false` e toglie dalla risposta l'eventuale ragionamento rimasto,
così all'operatore e alle misure arriva solo la risposta.

**Conseguenze.** Il doppio della memoria quando i due modelli lavorano insieme: su un PC da 16 GB
si può accendere la trappola solo quando serve (`docker compose stop ollama-trappola`).
