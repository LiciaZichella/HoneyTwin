const swaggerDocument = {
  openapi: "3.0.0",
  info: {
    title: "TicketFlow API",
    version: "1.0.0",
    description:
      "API della piattaforma di ticketing TicketFlow. Tutte le rotte, tranne registrazione e login, richiedono un token JWT nell'header Authorization.",
  },
  servers: [
    { url: "http://localhost:3000", description: "Sviluppo" },
    { url: "https://ticketflow-api-ymhc.onrender.com", description: "Produzione" },
  ],
  components: {
    securitySchemes: {
      bearerAuth: {
        type: "http",
        scheme: "bearer",
        bearerFormat: "JWT",
      },
    },
  },
  paths: {
    "/api/auth/register": {
      post: {
        tags: ["Autenticazione"],
        summary: "Registra un nuovo utente (sempre con ruolo cliente)",
        requestBody: {
          required: true,
          content: {
            "application/json": {
              schema: {
                type: "object",
                required: ["nome", "email", "password"],
                properties: {
                  nome: { type: "string", example: "Mario Rossi" },
                  email: { type: "string", example: "mario@test.com" },
                  password: { type: "string", example: "password123" },
                  azienda: { type: "string", example: "ACME" },
                },
              },
            },
          },
        },
        responses: {
          201: { description: "Utente creato (senza passwordHash)" },
          400: { description: "Email già registrata o dati non validi" },
        },
      },
    },

    "/api/auth/login": {
      post: {
        tags: ["Autenticazione"],
        summary: "Effettua il login e restituisce il token JWT",
        requestBody: {
          required: true,
          content: {
            "application/json": {
              schema: {
                type: "object",
                required: ["email", "password"],
                properties: {
                  email: { type: "string", example: "mario@test.com" },
                  password: { type: "string", example: "password123" },
                },
              },
            },
          },
        },
        responses: {
          200: { description: "Token JWT e dati utente" },
          401: { description: "Credenziali non valide" },
        },
      },
    },

    "/api/auth/me": {
      get: {
        tags: ["Autenticazione"],
        summary: "Restituisce l'utente corrente in base al token",
        security: [{ bearerAuth: [] }],
        responses: {
          200: { description: "Dati dell'utente autenticato" },
          401: { description: "Token mancante o non valido" },
        },
      },
    },

    "/api/tickets": {
      get: {
        tags: ["Ticket"],
        summary: "Elenco dei ticket",
        description:
          "Il cliente riceve solo i propri ticket e senza il campo prioritaInterna. Operatore e admin ricevono tutti i ticket.",
        security: [{ bearerAuth: [] }],
        responses: {
          200: { description: "Elenco dei ticket" },
          401: { description: "Token mancante o non valido" },
        },
      },
      post: {
        tags: ["Ticket"],
        summary: "Crea un ticket",
        description:
          "L'autore viene preso dal token, non dal body. SLA e scadenza sono calcolate dal server in base alla priorità.",
        security: [{ bearerAuth: [] }],
        requestBody: {
          required: true,
          content: {
            "application/json": {
              schema: {
                type: "object",
                required: ["area", "prodotto", "descrizione", "prioritaCliente", "criteriAccettazione"],
                properties: {
                  area: {
                    type: "string",
                    enum: ["scheda prodotto", "catalogo", "ordini", "reportistica", "accesso e utenti", "altro"],
                  },
                  prodotto: { type: "string", example: "Catalogo web" },
                  descrizione: { type: "string", example: "Il filtro per categoria non funziona" },
                  dettagli: { type: "array", items: { type: "string" } },
                  criteriAccettazione: {
                    type: "array",
                    items: { type: "string" },
                    example: ["Selezionando una categoria vedo solo i suoi prodotti"],
                  },
                  prioritaCliente: { type: "string", enum: ["bassa", "media", "alta", "urgente"] },
                },
              },
            },
          },
        },
        responses: {
          201: { description: "Ticket creato" },
          400: { description: "Dati non validi" },
        },
      },
    },

    "/api/tickets/{id}/stato": {
      patch: {
        tags: ["Ticket"],
        summary: "Cambia lo stato del ticket",
        description:
          "La transizione viene validata contro la macchina a stati definita sul server: 400 se la transizione non e' prevista, 403 se chi la richiede non ha i permessi per quella specifica transizione. Effetti collaterali: prendere in carico assegna il ticket a chi lo richiede, tornare ad aperto lo rilascia, chiudere registra la data di chiusura. Per la transizione da 'risolto' a 'in lavorazione' il campo motivo e' obbligatorio.",
        security: [{ bearerAuth: [] }],
        parameters: [
          { name: "id", in: "path", required: true, schema: { type: "string" } },
        ],
        requestBody: {
          required: true,
          content: {
            "application/json": {
              schema: {
                type: "object",
                properties: {
                  stato: {
                    type: "string",
                    enum: ["aperto", "in carico", "in lavorazione", "risolto", "chiuso"],
                  },
                  motivo: {
                    type: "string",
                    description: "Obbligatorio per la transizione da risolto a in lavorazione",
                  },
                },
              },
            },
          },
        },
        responses: {
          200: { description: "Ticket aggiornato" },
          400: { description: "Transizione non permessa oppure motivo mancante" },
          403: { description: "Permessi insufficienti per questa transizione" },
          404: { description: "Ticket non trovato" },
        },
      },
    },
        "/api/tickets/{id}": {
      get: {
        tags: ["Ticket"],
        summary: "Dettaglio di un ticket",
        description:
          "Accessibile solo all'autore del ticket e a operatori/admin. Autore e assegnatario sono espansi (populate) con i soli campi pubblici: passwordHash non viene mai incluso.",
        security: [{ bearerAuth: [] }],
        parameters: [{ name: "id", in: "path", required: true, schema: { type: "string" } }],
        responses: {
          200: { description: "Ticket trovato" },
          400: { description: "Id malformato" },
          403: { description: "Non autorizzato a vedere questo ticket" },
          404: { description: "Ticket non trovato" },
        },
      },
      delete: {
        tags: ["Ticket"],
        summary: "Elimina un ticket (solo Admin)",
        security: [{ bearerAuth: [] }],
        parameters: [{ name: "id", in: "path", required: true, schema: { type: "string" } }],
        responses: {
          200: { description: "Ticket eliminato" },
          403: { description: "Permessi insufficienti" },
          404: { description: "Ticket non trovato" },
        },
      },
    },

    "/api/tickets/{id}/assegna": {
      patch: {
        tags: ["Ticket"],
        summary: "Assegna o riassegna il ticket a un operatore (Operatore+)",
        description:
          "Prima di assegnare, il server verifica sul database che l'id fornito corrisponda a un utente esistente con ruolo 'operatore'. Il client non e' fonte di verita' nemmeno per l'assegnazione.",
        security: [{ bearerAuth: [] }],
        parameters: [{ name: "id", in: "path", required: true, schema: { type: "string" } }],
        requestBody: {
          required: true,
          content: {
            "application/json": {
              schema: {
                type: "object",
                required: ["assegnatario"],
                properties: {
                  assegnatario: {
                    type: "string",
                    description: "Id di un utente con ruolo operatore",
                  },
                },
              },
            },
          },
        },
        responses: {
          200: { description: "Ticket aggiornato" },
          400: { description: "L'assegnatario indicato non e' un operatore valido" },
          403: { description: "Permessi insufficienti" },
          404: { description: "Ticket non trovato" },
        },
      },
    },

    "/api/tickets/{id}/priorita-interna": {
      patch: {
        tags: ["Ticket"],
        summary: "Imposta la priorità interna (Operatore+)",
        description: "Campo visibile solo a operatori e admin: viene escluso dalle risposte destinate ai clienti.",
        security: [{ bearerAuth: [] }],
        parameters: [{ name: "id", in: "path", required: true, schema: { type: "string" } }],
        requestBody: {
          required: true,
          content: {
            "application/json": {
              schema: {
                type: "object",
                properties: {
                  prioritaInterna: { type: "string", enum: ["bassa", "media", "alta", "urgente"] },
                },
              },
            },
          },
        },
        responses: {
          200: { description: "Ticket aggiornato" },
          403: { description: "Permessi insufficienti" },
        },
      },
    },
        "/api/tickets/{id}/riapri": {
      post: {
        tags: ["Ticket"],
        summary: "Riapre un ticket chiuso (solo l'autore)",
        description:
          "Entro 72 ore dalla chiusura il ticket torna aperto immediatamente. Oltre le 72 ore viene creata una richiesta di riapertura che deve essere approvata da un operatore.",
        security: [{ bearerAuth: [] }],
        parameters: [{ name: "id", in: "path", required: true, schema: { type: "string" } }],
        requestBody: {
          required: true,
          content: {
            "application/json": {
              schema: {
                type: "object",
                required: ["motivoRiapertura"],
                properties: {
                  motivoRiapertura: {
                    type: "string",
                    example: "Il secondo criterio non è soddisfatto",
                  },
                },
              },
            },
          },
        },
        responses: {
          200: { description: "Ticket riaperto o richiesta registrata" },
          400: { description: "Ticket non chiuso o motivo mancante" },
          403: { description: "Solo l'autore può riaprire" },
        },
      },
    },

    "/api/tickets/{id}/approva-riapertura": {
      patch: {
        tags: ["Ticket"],
        summary: "Approva una richiesta di riapertura (Operatore+)",
        security: [{ bearerAuth: [] }],
        parameters: [{ name: "id", in: "path", required: true, schema: { type: "string" } }],
        responses: {
          200: { description: "Ticket riaperto" },
          400: { description: "Nessuna richiesta da approvare" },
          403: { description: "Permessi insufficienti" },
        },
      },
    },
        "/api/tickets/{id}/commenti": {
      get: {
        tags: ["Commenti"],
        summary: "Elenco dei commenti del ticket",
        description:
          "Accessibile all'autore del ticket e a operatori/admin. Il cliente riceve solo i commenti con interno=false: le note interne vengono escluse dalla query, non nascoste lato client.",
        security: [{ bearerAuth: [] }],
        parameters: [{ name: "id", in: "path", required: true, schema: { type: "string" } }],
        responses: {
          200: { description: "Elenco dei commenti" },
          403: { description: "Non autorizzato a vedere questi commenti" },
        },
      },
      post: {
        tags: ["Commenti"],
        summary: "Aggiunge un commento",
        description:
          "Il campo interno è forzato a false se chi scrive non è operatore o admin: un cliente non può creare note interne.",
        security: [{ bearerAuth: [] }],
        parameters: [{ name: "id", in: "path", required: true, schema: { type: "string" } }],
        requestBody: {
          required: true,
          content: {
            "application/json": {
              schema: {
                type: "object",
                required: ["testo"],
                properties: {
                  testo: { type: "string", example: "Ho riprodotto il problema" },
                  interno: { type: "boolean", description: "Solo per operatori e admin" },
                },
              },
            },
          },
        },
        responses: {
          201: { description: "Commento creato" },
          403: { description: "Non autorizzato a commentare" },
        },
      },
    },
        "/api/users": {
      get: {
        tags: ["Utenti"],
        summary: "Elenco di tutti gli utenti (solo Admin)",
        description: "Il campo passwordHash è sempre escluso dalla risposta.",
        security: [{ bearerAuth: [] }],
        responses: {
          200: { description: "Elenco utenti" },
          403: { description: "Permessi insufficienti" },
        },
      },
    },

    "/api/users/operatori": {
      get: {
        tags: ["Utenti"],
        summary: "Elenco degli operatori (Operatore+)",
        description: "Usato dal frontend per popolare la tendina di riassegnazione.",
        security: [{ bearerAuth: [] }],
        responses: {
          200: { description: "Elenco operatori" },
          403: { description: "Permessi insufficienti" },
        },
      },
    },

    "/api/users/{id}/ruolo": {
      patch: {
        tags: ["Utenti"],
        summary: "Cambia il ruolo di un utente (solo Admin)",
        description: "Un admin non può modificare il proprio ruolo: il server risponde 400.",
        security: [{ bearerAuth: [] }],
        parameters: [{ name: "id", in: "path", required: true, schema: { type: "string" } }],
        requestBody: {
          required: true,
          content: {
            "application/json": {
              schema: {
                type: "object",
                properties: {
                  ruolo: { type: "string", enum: ["cliente", "operatore", "admin"] },
                },
              },
            },
          },
        },
        responses: {
          200: { description: "Ruolo aggiornato" },
          400: { description: "Non puoi cambiare il tuo stesso ruolo" },
          403: { description: "Permessi insufficienti" },
        },
      },
    },

    "/api/users/{id}": {
      delete: {
        tags: ["Utenti"],
        summary: "Elimina un utente (solo Admin)",
        description: "Un admin non può eliminare se stesso.",
        security: [{ bearerAuth: [] }],
        parameters: [{ name: "id", in: "path", required: true, schema: { type: "string" } }],
        responses: {
          200: { description: "Utente eliminato" },
          400: { description: "Non puoi eliminare te stesso" },
          403: { description: "Permessi insufficienti" },
        },
      },
    },

    "/api/stats": {
      get: {
        tags: ["Statistiche"],
        summary: "Statistiche aggregate (Operatore+)",
        description:
          "Restituisce totale, distribuzione per stato e priorità, numero di ticket in ritardo e tempo medio di risoluzione in ore.",
        security: [{ bearerAuth: [] }],
        responses: {
          200: { description: "Statistiche" },
          403: { description: "Permessi insufficienti" },
        },
      },
    },
  },
};

module.exports = swaggerDocument;