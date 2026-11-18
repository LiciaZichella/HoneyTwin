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

**Scelta registrata (novembre).** `qwen3:8b` per tutto il progetto: rientra nella fascia 7–8B
della proposta, supporta tool e output strutturato, e le due istanze (reale e trappola) stanno
anche su un PC da 16 GB. Per sviluppare su PC lenti si usa `qwen3:4b`; `qwen3:30b-a3b`
(quantizzato Q4, circa 19 GB) è previsto solo per AgentDojo, se l'8B non basta.
Il client imposta `think: false`: Qwen3 non scrive il ragionamento prima della risposta,
che arriva più rapida e senza testo da filtrare.

**Conseguenze.** Il doppio della memoria quando i due modelli lavorano insieme: su un PC da 16 GB
si può accendere la trappola solo quando serve (`docker compose stop ollama-trappola`).
