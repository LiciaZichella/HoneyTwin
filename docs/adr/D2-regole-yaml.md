# D2. Le regole dei permessi sono dichiarative, in YAML

**Contesto.** Il guardiano deve decidere su ogni chiamata ai tool. Se le regole fossero codice
Python sparso, sarebbe difficile verificarle, spiegarle nel documento e cambiarle per un nuovo scenario.

**Decisione.** Le regole stanno in `scenari/<scenario>/regole.yaml`, validate dal contratto
`InsiemeRegole`. Il guardiano le valuta in ordine; ciò che non è consentito è negato (minimo privilegio).
Le condizioni possono riguardare il valore di un argomento e la sua **provenienza**
(operatore, sistema, non fidato), sul modello di Progent e CaMeL.

**Alternative scartate.** Un linguaggio di policy completo (es. OPA/Rego): più potente ma
fuori portata per i tempi del progetto. Regole scritte dal modello: escluse, perché il modello
è proprio il componente che può essere manipolato.

**Conseguenze.** Aggiungere uno scenario = scrivere un nuovo file YAML, senza toccare il guardiano.
Ogni regola ha almeno un test in `tests/test_guardiano.py` (TicketFlow) o `tests/test_agentdojo.py` (AgentDojo).
