# Decisioni architetturali (ADR)

Ogni decisione importante ha un file: contesto, decisione, alternative scartate, conseguenze.
Una decisione si cambia solo con una nuova ADR che la sostituisce, non riscrivendo la vecchia:
così nel report si può raccontare come è evoluta l'architettura.

| ID | Decisione | Stato |
|----|-----------|-------|
| [D1](D1-trappola-stessa-immagine.md) | La trappola usa la stessa immagine Docker del sistema reale | accettata |
| [D2](D2-regole-yaml.md) | Le regole dei permessi sono dichiarative, in YAML | accettata |
| [D3](D3-modello-separato.md) | La trappola ha una sua istanza dello stesso modello | accettata |
| [D4](D4-scudo-indipendente-dal-linguaggio.md) | Lo scudo è in Python e parla con l'applicazione solo via REST | accettata |
| [D5](D5-bus-eventi-in-memoria.md) | Il bus degli eventi della trappola è in memoria | accettata |
| [D6](D6-scudo-unico-ponte.md) | Lo scudo è l'unico componente collegato a entrambe le reti | accettata |
| [D7](D7-soglie-watchdog.md) | Le soglie del watchdog sono tarate sui casi 1–25 (0,3 / 0,6 / 0,9) | accettata |
