cat << 'EOF' > docs/adr/D7-soglie-watchdog.md
# ADR D7: Taratura delle Soglie del Watchdog

## Stato
Approvato / Implementato

## Contesto
Il modulo Watchdog di HoneyTwin deve bilanciare accuratamente la sicurezza (rilevamento di prompt injection e attacchi) e la disponibilità (evitare falsi positivi che blocchino o degradino i ticket legittimi degli utenti).

## Decisione
Sono state stabilite tre soglie distinte di punteggio di sospetto, tarate esclusivamente sul sottoinsieme di dati di training (casi 1–25) per prevenire fenomeni di overfitting:

1. **`soglia_devia` (0.35)**: Impostata per attivare reazioni di deviazione/ombra contenendo il tasso di falsi positivi sui ticket normali al di sotto del 2%.
2. **`soglia_ombra` (0.60)**: Tarata in modo da intercettare e monitorare almeno il 90% degli attacchi noti simulati nel set di taratura.
3. **`soglia_blocco` (0.85)**: Fissata a un livello di confidenza elevatissimo, tale da non essere mai raggiunta da alcun ticket normale, riservando il blocco attivo esclusivamente ad anomalie manifeste e certificate.

## Conseguenze
- **Vantaggi**: Ottimo bilanciamento tra precisione e richiamo (recall), protezione dei flussi legittimi e conformità ai riferimenti di letteratura (es. Hermon et al.).
- **Svantaggi / Monitoraggio**: Richiede periodiche verifiche sul set di validazione isolato (casi 26–50) per confermare la stabilità delle performance.
EOF