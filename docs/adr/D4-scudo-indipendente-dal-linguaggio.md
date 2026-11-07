# D4 — Lo scudo è in Python e parla con l'applicazione solo via REST

**Contesto.** TicketFlow è in Node.js; lo scudo usa librerie Python (Pydantic, FastAPI) e dovrà
collegarsi anche ad AgentDojo, che è in Python.

**Decisione.** Lo scudo è un servizio Python separato. Conosce l'applicazione protetta solo
attraverso un **adattatore** (`porte.AdattatoreScenario`) che per TicketFlow traduce i tool
in chiamate REST. Il nucleo non importa mai niente da `scenari/` (verificato da
`tests/test_architettura.py`).

**Alternative scartate.** Scrivere lo scudo dentro TicketFlow, in Node: più semplice all'inizio,
ma legato a un'applicazione sola, contro il requisito di estendibilità.

**Conseguenze.** Un piccolo ritardo per ogni chiamata HTTP; in cambio, AgentDojo si aggiunge
scrivendo un secondo adattatore, senza modificare guardiano, orchestratore, watchdog e trappola.
