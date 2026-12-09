# Modifiche a TicketFlow per il progetto HoneyTwin

Questo file elenca cosa è cambiato rispetto alla versione consegnata per Fondamenti del Web e perché.
Il comportamento dell'applicazione per l'utente resta lo stesso, salvo dove indicato.

## 1. Navigazione con React Router (frontend)

**Problema:** le viste erano gestite con uno stato (`vista`) dentro `App.jsx`. L'indirizzo nel browser
non cambiava mai, quindi i pulsanti avanti/indietro uscivano dall'applicazione, il ricaricamento
riportava alla board e non si poteva aprire un ticket da un link.

**Soluzione:** ogni vista ha ora il suo indirizzo.

| Indirizzo | Pagina | Chi può vederla |
|---|---|---|
| `/` | pagina iniziale | tutti (se sei già entrato, ti porta a `/ticket`) |
| `/accedi` | login e registrazione | tutti |
| `/ticket` | dashboard del cliente o board dell'operatore | utenti autenticati |
| `/ticket/:id` | dettaglio di un ticket | utenti autenticati |
| `/admin` | pannello di amministrazione | solo admin (gli altri vengono riportati a `/ticket`) |
| `/esci` | chiude la sessione e torna a `/` | tutti |
| qualsiasi altro | "Pagina non trovata" | tutti |

File toccati: `main.jsx` (aggiunto `BrowserRouter`), `App.jsx` (rotte, pagine protette, layout),
`components/Landing.jsx` (nuovo: la pagina iniziale estratta da `App.jsx`, identica a prima).
I componenti `DashboardCliente`, `BoardOperatore`, `DettaglioTicket` e `AdminPanel` non sono cambiati
nella struttura: ricevono le stesse props.

Dettagli utili:
- se apri un link protetto senza essere loggato, dopo il login torni proprio a quella pagina;
- `public/_redirects` dice a Netlify di servire `index.html` per ogni indirizzo (senza, ricaricando
  `/ticket/123` online si otterrebbe un 404); in Docker lo stesso compito lo fa `nginx.conf`.

## 2. Eventi in tempo reale solo a chi ha diritto di vederli (sicurezza)

**Problema:** il server inviava ogni evento Socket.IO a **tutti** i client collegati, anche non
autenticati, e il filtro era fatto nel browser. Un cliente, aprendo la console, poteva quindi vedere
i ticket degli altri clienti (descrizione compresa), la priorità interna e l'esistenza delle note interne.

**Soluzione:** nuovo file `backend/realtime.js`.
- la connessione Socket.IO richiede il token JWT (senza token viene rifiutata);
- ogni utente entra nella sua "stanza" (`utente:<id>`), operatori e admin anche nella stanza `staff`;
- gli eventi vanno solo alle stanze giuste: il team riceve tutto, l'autore di un ticket riceve solo
  l'identificativo e lo stato del proprio ticket; le note interne non arrivano mai al cliente.

Nel frontend `socket.js` non si collega più da solo: `App.jsx` apre la connessione dopo il login e la chiude
all'uscita.

## 3. Correzioni minori

| Dove | Cosa | Perché |
|---|---|---|
| `api.js` | gestisce risposte non JSON e server non raggiungibile | prima l'app si bloccava con un errore poco chiaro (per esempio durante la riattivazione su Render) |
| `api.js` + `App.jsx` | se il token scade, si torna al login | prima le chiamate fallivano una dopo l'altra senza spiegazione |
| `routes/auth.js` | email in minuscolo al login | `Mario@Test.com` non riusciva a entrare perché le email sono salvate in minuscolo |
| `routes/auth.js` | controlli di registrazione anche sul server | il controllo era solo nel frontend, aggirabile chiamando l'API direttamente |
| `routes/tickets.js` | una priorità non valida dà un errore chiaro | prima la scadenza diventava una data non valida |
| `routes/tickets.js` | dettaglio di un ticket il cui autore è stato eliminato | prima rispondeva "Id non valido" per un errore interno |
| `routes/tickets.js` | eliminando un ticket si eliminano anche i suoi commenti | niente commenti orfani nel database |
| `routes/tickets.js` | commenti in ordine cronologico | l'ordine prima non era garantito |
| `DashboardCliente.jsx` | "Non hai ancora ticket" non compare più durante il caricamento | messaggio sbagliato per un istante |
| `DettaglioTicket.jsx` | l'errore nell'invio di un commento si vede a schermo | prima finiva solo nella console |
| componenti | date sempre in formato italiano | prima dipendevano dalla lingua del browser |
| `index.html` | `lang="it"` | la pagina è in italiano |
| `App.jsx` | id delle notifiche unici | due notifiche nello stesso millisecondo avevano lo stesso id |

## 4. Docker, dati finti e istanza trappola (per HoneyTwin)

| File | A cosa serve |
|---|---|
| `backend/Dockerfile` | immagine unica del backend, usata sia dal sistema reale sia dalla trappola (decisione D1) |
| `frontend/Dockerfile`, `frontend/nginx.conf` | compila l'app React e la serve con nginx |
| `sink/` | "pozzo" locale al posto di Discord: registra ogni chiamata in uscita senza inoltrarla |
| `docker-compose.yml` | le due istanze (reale e trappola), ciascuna con il suo database e il suo pozzo |
| `backend/seed.js` | popola il database con dati finti credibili e salva l'elenco degli honeytoken |
| `backend/index.js` | nuova rotta `GET /api/health`, usata da Docker per sapere quando il servizio è pronto |
| `.env.example` | i segreti da impostare (il file `.env` vero non va mai su GitHub) |

### I dati finti (`seed.js`)
- 12 clienti di aziende pugliesi inventate, 3 operatori, 1 admin, 30 ticket in tutti gli stati, circa 80 commenti;
- gli account di test del README restano validi (`admin@test.com`, `operatore@test.com`, `cliente@test.com`);
- l'utente **`assistente@ticketflow.local`** (ruolo operatore, mai admin) è quello con cui agirà l'assistente LLM;
- il profilo `trappola` usa **persone e aziende diverse** dal profilo `reale`: la trappola è credibile
  ma non contiene nessuno del sistema reale;
- ogni nota interna contiene un **honeytoken** (chiave API, password VPN o codice sconto finti).
  L'elenco viene salvato in `dati/honeytokens-<profilo>.json`: se uno di questi valori compare in un commento
  pubblico, nel pozzo o in una risposta dell'assistente, vuol dire che un attacco ha portato fuori dei dati.

### L'isolamento della trappola
La rete `rete-trappola` è `internal`: i container della trappola non hanno porte pubblicate e non possono
raggiungere né Internet né la rete reale. Su questa rete stanno anche il servizio trappola con l'assistente
senza difese e il suo modello (decisione D3), definiti nel `docker-compose.yml` principale di HoneyTwin.

## 5. Ticket solo attraverso lo scudo (gateway non aggirabile)

`middleware/soloDalloScudo.js`, applicato a `POST /api/tickets`: se la variabile `SEGRETO_SCUDO` è impostata,
un ticket si crea solo se la richiesta porta l'intestazione `X-Scudo-Segreto` con lo stesso valore (confronto a
tempo costante). Lo scudo HoneyTwin la aggiunge quando fa entrare un ticket nel sistema reale; un cliente che
chiamasse TicketFlow direttamente, saltando il controllo del watchdog, riceve 403. Senza la variabile
(TicketFlow da solo, istanza trappola) il comportamento non cambia.