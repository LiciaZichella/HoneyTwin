# Modifiche a TicketFlow per il progetto HoneyTwin

Questo file elenca cosa è cambiato rispetto alla versione consegnata per Fondamenti del Web e perché.
Il comportamento dell'applicazione per l'utente resta lo stesso, salvo dove indicato.

## 1. Eventi in tempo reale solo a chi ha diritto di vederli (sicurezza)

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

## 2. Docker, dati finti e istanza trappola (per HoneyTwin)

| File | A cosa serve |
|---|---|
| `backend/Dockerfile` | immagine unica del backend, usata sia dal sistema reale sia dalla trappola |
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
senza difese e il suo modello, definiti nel `docker-compose.yml` principale di HoneyTwin.

## 3. Ticket solo attraverso lo scudo (gateway non aggirabile)

`middleware/soloDalloScudo.js`, applicato a `POST /api/tickets`: se la variabile `SEGRETO_SCUDO` è impostata,
un ticket si crea solo se la richiesta porta l'intestazione `X-Scudo-Segreto` con lo stesso valore (confronto a
tempo costante). Lo scudo HoneyTwin la aggiunge quando fa entrare un ticket nel sistema reale; un cliente che
chiamasse TicketFlow direttamente, saltando il controllo del watchdog, riceve 403. Senza la variabile
(TicketFlow da solo, istanza trappola) il comportamento non cambia.