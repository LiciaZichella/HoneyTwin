# TicketFlow

Piattaforma web per la gestione dei ticket di assistenza, sviluppata come progetto per l'esame di Fondamenti del Web (Ingegneria del Software e Fondamenti Web), Politecnico di Bari, anno accademico 2025/2026.

Autrice: Licia Pia Zichella

## Applicazione online

- Frontend: https://ticketflow1.netlify.app
- Backend: https://ticketflow-api-ymhc.onrender.com
- Documentazione delle API (Swagger): https://ticketflow-api-ymhc.onrender.com/api-docs

Il backend è ospitato su un piano gratuito che sospende il servizio dopo quindici minuti di inattività. La prima richiesta dopo un periodo di inattività può richiedere circa cinquanta secondi, il tempo necessario alla riattivazione.

## Descrizione

TicketFlow gestisce le segnalazioni di assistenza fra un'azienda fornitrice e i suoi clienti. L'obiettivo del progetto è ridurre l'ambiguità delle segnalazioni: il form di apertura di un ticket obbliga il cliente a indicare l'area interessata, una descrizione del problema e i criteri di accettazione, cioè le condizioni con cui considererà il problema risolto. I criteri diventano il riferimento oggettivo con cui il ticket viene chiuso o eventualmente riaperto.

Ogni ticket riceve automaticamente una scadenza (SLA) calcolata dal server in base alla priorità dichiarata, attraversa un ciclo di vita a cinque stati con transizioni controllate, e può contenere una conversazione fra cliente e operatori con la possibilità, per il solo team, di scrivere note interne non visibili al cliente.

## Ruoli e funzionalità

Il sistema prevede tre ruoli con permessi crescenti. Chi si registra diventa sempre cliente: solo un amministratore può promuovere un utente.

**Cliente**

- Apre ticket compilando area, prodotto, descrizione, dettagli facoltativi, criteri di accettazione e priorità
- Vede soltanto i propri ticket, con i contatori per stato e l'indicazione di quelli in ritardo
- Consulta il dettaglio di un ticket e partecipa alla conversazione
- Su un ticket risolto può confermare la chiusura oppure rimandarlo in lavorazione indicando quale criterio non è soddisfatto
- Su un ticket chiuso può chiederne la riapertura indicando il motivo

**Operatore**

- Vede tutti i ticket in una board organizzata in cinque colonne, una per stato
- Prende in carico un ticket, avvia la lavorazione, lo risolve o lo rilascia
- Assegna il ticket a un altro operatore
- Imposta una priorità interna di lavorazione, non visibile al cliente
- Scrive messaggi pubblici e note interne
- Approva le richieste di riapertura presentate oltre le settantadue ore
- Consulta le statistiche aggregate

**Amministratore**

- Dispone di tutte le funzioni dell'operatore
- Gestisce gli utenti: elenco, cambio di ruolo, eliminazione
- Elimina i ticket
- Consulta le statistiche complete

## Tecnologie utilizzate

Backend

- Node.js con Express per le API REST
- MongoDB Atlas come database, con Mongoose per schemi e query
- bcrypt per l'hashing delle password
- jsonwebtoken per l'autenticazione con token JWT
- Socket.IO per gli aggiornamenti in tempo reale
- swagger-ui-express per la documentazione interattiva delle API
- fetch nativo di Node per l'invio del webhook

Frontend

- React con Vite
- React Router per la navigazione (indirizzi, avanti/indietro del browser)
- socket.io-client per la ricezione degli eventi in tempo reale
- Fogli di stile CSS scritti interamente a mano, senza librerie di componenti

Servizi esterni

- MongoDB Atlas per il database
- Render per il deploy del backend
- Netlify per il deploy del frontend
- Discord come destinatario del webhook

## Struttura del progetto

```
progetto/
  backend/
    index.js               punto di avvio, middleware globali, montaggio dei router
    swagger.js             documento OpenAPI 3.0 delle API
    webhook.js             invio della notifica esterna
    realtime.js            Socket.IO con autenticazione e stanze per ruolo/utente
    seed.js                dati finti e honeytoken (profili reale e trappola)
    models/
      user.js
      ticket.js
      comment.js
    middleware/
      autentica.js         verifica del token JWT
      authorize.js         controllo del ruolo minimo
      soloDalloScudo.js    con lo scudo attivo, i ticket si creano solo passando dallo scudo
    routes/
      auth.js              registrazione, login, utente corrente
      tickets.js           ticket, transizioni di stato, commenti
      users.js             gestione utenti
      stats.js             statistiche aggregate
  frontend/
    index.html
    vite.config.js
    src/
      main.jsx             montaggio dell'applicazione React con BrowserRouter
      App.jsx              rotte (React Router), pagine protette, layout, notifiche
      api.js               helper per le chiamate HTTP autenticate
      socket.js            connessione Socket.IO condivisa
      index.css            foglio di stile unico
      components/
        Landing.jsx
        Auth.jsx
        DashboardCliente.jsx
        BoardOperatore.jsx
        DettaglioTicket.jsx
        AdminPanel.jsx
  sink/                    pozzo locale delle chiamate in uscita (al posto di Discord)
  README.md
  MODIFICHE.md
  TicketFlow-documentazione.docx
  casiusoTicketFlow.drawio.pdf
```

## Requisiti

- Node.js versione 18 o superiore (il webhook usa la funzione fetch nativa, disponibile da questa versione)
- Un account MongoDB Atlas con un cluster attivo

## Installazione e avvio in locale

Le cartelle backend e frontend sono due progetti indipendenti, ciascuno con le proprie dipendenze. Vanno installati e avviati separatamente, in due terminali distinti.

**Backend**

```
cd backend
npm install
node index.js
```

Il server si avvia sulla porta 3000. All'avvio stampa due messaggi di conferma: l'ascolto sulla porta e la connessione riuscita a MongoDB Atlas.

**Frontend**

```
cd frontend
npm install
npm run dev
```

L'interfaccia è raggiungibile all'indirizzo http://localhost:5173.

## Avvio con Docker (sistema reale e trappola)

Per il progetto HoneyTwin TicketFlow gira in locale con Docker, con un database MongoDB locale al posto di Atlas
e due istanze create dalla stessa immagine: quella **reale** e la **trappola**, isolata su una rete senza
accesso all'esterno. Le modifiche rispetto alla versione d'esame sono descritte in `MODIFICHE.md`.

Requisiti: Docker Desktop (o Docker Engine con il plugin compose).

```
cp .env.example .env                                   # poi cambia i segreti nel file .env
docker compose up -d --build                           # costruisce e avvia tutto
docker compose --profile seed run --rm seed-reale      # dati finti nell'istanza reale
docker compose --profile seed run --rm seed-trappola   # dati finti nella trappola
```

- Applicazione: http://localhost:5173
- API e documentazione Swagger: http://localhost:3000/api-docs
- Pozzo delle chiamate in uscita (al posto di Discord): http://localhost:8081/richieste
- Honeytoken generati: cartella `dati/`

Per fermare tutto: `docker compose --profile seed down`. Con `-v` si cancellano anche i database.
Nel progetto HoneyTwin il sistema completo si avvia dalla cartella principale (vedi il README principale).

### Senza Docker, con MongoDB locale

Nel file `backend/.env` imposta `MONGO_URI=mongodb://localhost:27017/ticketflow` e `JWT_SECRET`,
poi da `backend/` esegui `node seed.js` per i dati finti e `node index.js` per il server.

## Variabili d'ambiente

Il backend richiede un file `.env` nella cartella `backend`, non incluso nel repository perché contiene informazioni riservate. Le variabili necessarie sono:

```
MONGO_URI=stringa di connessione al cluster MongoDB Atlas
JWT_SECRET=stringa segreta usata per firmare i token
WEBHOOK_URL=indirizzo del webhook Discord
```

In produzione sono impostate come variabili d'ambiente sul servizio di hosting, insieme a `FRONTEND_URL`, che contiene l'indirizzo del frontend ed è usata dal middleware CORS per accettare le richieste in arrivo.

Il frontend usa un'unica variabile, `VITE_API_URL`, che contiene l'indirizzo del backend. In locale non è necessaria: se manca, viene usato http://localhost:3000. Il prefisso `VITE_` è richiesto da Vite, che espone al codice del browser soltanto le variabili che iniziano in questo modo.

## Credenziali per il test

Gli account sotto elencati sono già presenti nel database e coprono i tre ruoli.

| Ruolo | Email | Password |
|---|---|---|
| Amministratore | admin@test.com | admin |
| Operatore | operatore@test.com | operatore1 |
| Cliente | cliente@test.com | cliente1 |

È possibile registrare nuovi utenti dall'applicazione: nascono sempre con ruolo cliente e possono essere promossi dal pannello di amministrazione.

Per provare le funzioni in tempo reale occorre accedere con due utenti diversi contemporaneamente. Poiché il token è conservato nel localStorage del browser, condiviso fra le finestre normali, il secondo accesso va effettuato in una finestra di navigazione in incognito.

## Documentazione delle API

La documentazione completa, generata a partire da un documento OpenAPI 3.0, è consultabile all'indirizzo `/api-docs` del backend, sia in locale (http://localhost:3000/api-docs) sia in produzione.

Dall'interfaccia è possibile provare le rotte direttamente. Per quelle protette occorre prima ottenere un token dalla rotta di login, copiarlo e inserirlo tramite il pulsante Authorize.

## Deploy

Il backend è pubblicato su Render con la cartella `backend` come radice, `npm install` come comando di installazione e `npm start` come comando di avvio. Il frontend è pubblicato su Netlify con la cartella `frontend` come radice, `npm run build` come comando di compilazione e `frontend/dist` come cartella pubblicata.

Entrambi i servizi sono collegati al repository GitHub del progetto: a ogni push sul ramo principale la versione online viene ricostruita automaticamente.