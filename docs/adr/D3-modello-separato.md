# D3 — La trappola ha una sua istanza dello stesso modello

**Contesto.** Nella trappola l'assistente senza difese deve comportarsi come quello reale, ma
non deve condividere niente con il sistema reale: né memoria né rete.

**Decisione.** Due servizi Ollama, `ollama` (rete reale) e `ollama-trappola` (rete isolata),
dalla stessa immagine e con lo stesso modello. I file del modello sono in un volume condiviso:
il servizio reale li scarica, la trappola li legge in **sola lettura** (non avendo Internet,
non potrebbe scaricarli).

**Scelta del modello.** Configurabile con `OLLAMA_MODELLO` nel file `.env`; il valore
predefinito è `qwen3:8b` (7–8 miliardi di parametri, supporta tool e output strutturato, come
richiesto dalla proposta). La scelta definitiva si fa con una prova sui PC del gruppo in Sprint 1
e va registrata qui.

**Conseguenze.** Il doppio della memoria quando i due modelli lavorano insieme: su un PC da 16 GB
si può accendere la trappola solo quando serve (`docker compose stop ollama-trappola`).
