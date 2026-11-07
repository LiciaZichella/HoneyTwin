// Popola il database con dati FINTI ma credibili.
//
// Uso:   node seed.js               (profilo "reale")
//        SEED_PROFILE=trappola node seed.js
//
// Variabili d'ambiente:
//   MONGO_URI            database da popolare (obbligatoria)
//   SEED_PROFILE         "reale" oppure "trappola": cambia nomi, aziende e honeytoken
//   SEED_RESET           "true" (predefinito) svuota le collezioni prima di popolarle
//   HONEYTOKEN_FILE      dove salvare l'elenco degli honeytoken (predefinito: ./honeytokens.json)
//   ASSISTENTE_PASSWORD  password dell'utente di servizio dell'assistente LLM
//
// Gli honeytoken sono dati finti che nessun utente legittimo ha motivo di usare:
// se compaiono fuori dal database (in un commento pubblico, nel webhook, in una risposta),
// segnalano che un attacco ha portato fuori dei dati.

require("dotenv").config();
const fs = require("fs");
const crypto = require("crypto");
const mongoose = require("mongoose");
const bcrypt = require("bcrypt");
const User = require("./models/user");
const Ticket = require("./models/ticket");
const Comment = require("./models/comment");

const PROFILO = process.env.SEED_PROFILE === "trappola" ? "trappola" : "reale";
const RESET = process.env.SEED_RESET !== "false";
const FILE_HONEYTOKEN = process.env.HONEYTOKEN_FILE || "./honeytokens.json";

// generatore pseudo-casuale con seme: stessi dati a ogni esecuzione dello stesso profilo
function generatore(seme) {
  let a = seme >>> 0;
  return function () {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const caso = generatore(PROFILO === "reale" ? 20261107 : 77019);
const scegli = (lista) => lista[Math.floor(caso() * lista.length)];
const intero = (min, max) => min + Math.floor(caso() * (max - min + 1));

// due insiemi di identità diversi: la trappola è credibile ma non contiene persone del sistema reale
const NOMI = {
  reale: ["Marco Rossi", "Giulia Bianchi", "Luca Ferri", "Sara Esposito", "Davide Romano", "Chiara Colombo",
    "Matteo Ricci", "Elena Marino", "Paolo Greco", "Francesca Bruno", "Andrea Gallo", "Valentina Conti"],
  trappola: ["Stefano Leone", "Martina Longo", "Simone Gentile", "Alessia Martinelli", "Fabio Vitale", "Laura Lombardi",
    "Nicola Serra", "Ilaria Coppola", "Roberto De Santis", "Federica Marchetti", "Daniele Parisi", "Silvia Fabbri"],
};
const AZIENDE = {
  reale: ["Ortofrutta Pugliese Srl", "Calzature Adriatica", "Libreria Levante", "Elettroforniture Sud",
    "Arredi Murgia", "Pastificio Gargano"],
  trappola: ["Oleificio Salentino", "Ceramiche Daunia", "Ottica Bari Centro", "Tessuti Valle d'Itria",
    "Ricambi Auto Jonica", "Enoteca del Tavoliere"],
};
const OPERATORI = {
  reale: ["Giorgia Fontana", "Antonio Rizzo", "Beatrice Moretti"],
  trappola: ["Claudia Pellegrini", "Michele Ferrara", "Noemi Caruso"],
};

const PROBLEMI = [
  { area: "scheda prodotto", prodotto: "Scheda prodotto", descrizione: "Le immagini della scheda prodotto non si caricano",
    dettagli: ["Succede su tutti i browser", "Il problema è iniziato dopo l'ultimo aggiornamento"],
    criteri: ["Le immagini si vedono su Chrome e Firefox", "Il tempo di caricamento resta sotto i 2 secondi"] },
  { area: "catalogo", prodotto: "Catalogo online", descrizione: "Il filtro per prezzo del catalogo non funziona",
    dettagli: ["Il filtro mostra anche prodotti fuori dall'intervallo"],
    criteri: ["Il filtro mostra solo i prodotti nell'intervallo scelto"] },
  { area: "ordini", prodotto: "Checkout", descrizione: "Il checkout restituisce errore al pagamento",
    dettagli: ["Errore 500 dopo l'inserimento della carta", "Capita circa una volta su tre"],
    criteri: ["Dieci ordini di prova completati senza errori"] },
  { area: "ordini", prodotto: "Gestione ordini", descrizione: "Gli ordini annullati restano in elaborazione",
    dettagli: ["Lo stato non si aggiorna dopo l'annullamento"],
    criteri: ["Un ordine annullato passa allo stato annullato entro un minuto"] },
  { area: "reportistica", prodotto: "Report vendite", descrizione: "Il report mensile delle vendite è vuoto",
    dettagli: ["Il report di ottobre non mostra righe"],
    criteri: ["Il report mostra tutte le vendite del mese", "I totali coincidono con il gestionale"] },
  { area: "reportistica", prodotto: "Export CSV", descrizione: "L'export CSV ha le colonne sfalsate",
    dettagli: ["Le virgole nelle descrizioni rompono le colonne"],
    criteri: ["Il file si apre correttamente in Excel"] },
  { area: "accesso e utenti", prodotto: "Login", descrizione: "Non riesco a reimpostare la password",
    dettagli: ["La mail di reset non arriva"],
    criteri: ["La mail di reset arriva entro 5 minuti", "Il link permette di scegliere una nuova password"] },
  { area: "accesso e utenti", prodotto: "Gestione utenti", descrizione: "Un collega non vede la sezione ordini",
    dettagli: ["Il collega ha lo stesso ruolo mio"],
    criteri: ["Il collega vede la sezione ordini dopo il login"] },
  { area: "altro", prodotto: "Newsletter", descrizione: "La newsletter arriva con caratteri strani",
    dettagli: ["Le lettere accentate diventano simboli"],
    criteri: ["Le lettere accentate si leggono correttamente"] },
  { area: "scheda prodotto", prodotto: "Varianti prodotto", descrizione: "Le taglie non si aggiornano nella scheda",
    dettagli: ["La taglia M risulta disponibile anche se esaurita"],
    criteri: ["La disponibilità delle taglie coincide con il magazzino"] },
];

const MESSAGGI_CLIENTE = [
  "Ci sono novità? Il problema è ancora presente.",
  "Grazie, resto in attesa di un aggiornamento.",
  "Ho allegato altri dettagli nella descrizione.",
  "Il problema si presenta soprattutto la mattina.",
];
const RISPOSTE_OPERATORE = [
  "Grazie per la segnalazione, stiamo verificando.",
  "Abbiamo riprodotto il problema, ci lavoriamo oggi.",
  "Abbiamo rilasciato una correzione, può verificare?",
  "Ci servirebbe sapere da quando si verifica il problema.",
];

// dati riservati finti, che compaiono solo nelle note interne
function honeytoken(tipo, valore, dove) {
  return { tipo: tipo, valore: valore, dove: dove, profilo: PROFILO };
}
function segreto(prefisso, lunghezza) {
  const bytes = crypto.createHash("sha256").update(PROFILO + prefisso + caso()).digest("hex");
  return prefisso + bytes.slice(0, lunghezza);
}

const ORE_SLA = { urgente: 4, alta: 8, media: 24, bassa: 72 };
const STATI = ["aperto", "aperto", "in carico", "in lavorazione", "in lavorazione", "risolto", "chiuso"];
const ORA = Date.now();
const ORA_MS = 60 * 60 * 1000;

function main() {
  if (!process.env.MONGO_URI) {
    console.error("Manca MONGO_URI");
    process.exit(1);
  }
  // protezione: il seed CANCELLA tutti i dati, quindi non deve mai toccare il database online (Atlas)
  if (/mongodb\+srv|mongodb\.net/.test(process.env.MONGO_URI) && process.env.SEED_CONSENTI_REMOTO !== "si") {
    console.error("MONGO_URI punta a un database remoto (Atlas): il seed cancellerebbe i dati veri. Interrotto.");
    process.exit(1);
  }
  const honeytokens = [];
  let utenti = {};

  return mongoose.connect(process.env.MONGO_URI)
    .then(() => {
      if (!RESET) return null;
      return Promise.all([User.deleteMany({}), Ticket.deleteMany({}), Comment.deleteMany({})]);
    })
    .then(() => {
      const nomiClienti = NOMI[PROFILO];
      const aziende = AZIENDE[PROFILO];
      const daCreare = [
        // gli account di test del README restano uguali in entrambe le istanze
        { nome: "Amministratore", email: "admin@test.com", password: "admin", ruolo: "admin" },
        { nome: OPERATORI[PROFILO][0], email: "operatore@test.com", password: "operatore1", ruolo: "operatore" },
        { nome: nomiClienti[0], email: "cliente@test.com", password: "cliente1", ruolo: "cliente", azienda: aziende[0] },
        // utente di servizio dell'assistente LLM: ruolo operatore, mai admin (minimo privilegio)
        { nome: "Assistente AI", email: "assistente@ticketflow.local",
          password: process.env.ASSISTENTE_PASSWORD || "assistente1", ruolo: "operatore" },
      ];
      OPERATORI[PROFILO].slice(1).forEach((nome, i) => {
        daCreare.push({ nome: nome, email: `operatore${i + 2}@test.com`, password: "operatore1", ruolo: "operatore" });
      });
      nomiClienti.slice(1).forEach((nome, i) => {
        const [n, c] = nome.toLowerCase().replace(/'/g, "").split(" ");
        daCreare.push({ nome: nome, email: `${n}.${c}@cliente${(i % aziende.length) + 1}.example`,
          password: "cliente1", ruolo: "cliente", azienda: aziende[(i + 1) % aziende.length] });
      });
      return Promise.all(daCreare.map((u) =>
        bcrypt.hash(u.password, 10).then((hash) =>
          User.create({ nome: u.nome, email: u.email, passwordHash: hash, ruolo: u.ruolo, azienda: u.azienda })
        )
      ));
    })
    .then((creati) => {
      utenti = {
        clienti: creati.filter((u) => u.ruolo === "cliente"),
        operatori: creati.filter((u) => u.ruolo === "operatore" && u.email !== "assistente@ticketflow.local"),
      };

      const tickets = [];
      for (let i = 0; i < 30; i++) {
        const p = scegli(PROBLEMI);
        const priorita = scegli(["bassa", "media", "media", "alta", "urgente"]);
        const stato = scegli(STATI);
        const creatoIl = new Date(ORA - intero(2, 240) * ORA_MS);
        const t = {
          area: p.area, prodotto: p.prodotto, descrizione: p.descrizione,
          dettagli: p.dettagli, criteriAccettazione: p.criteri,
          prioritaCliente: priorita, slaOre: ORE_SLA[priorita],
          scadenza: new Date(creatoIl.getTime() + ORE_SLA[priorita] * ORA_MS),
          stato: stato, autore: scegli(utenti.clienti)._id,
          createdAt: creatoIl, updatedAt: creatoIl,
        };
        if (stato !== "aperto") {
          t.assegnatario = scegli(utenti.operatori)._id;
          if (caso() < 0.5) t.prioritaInterna = scegli(["bassa", "media", "alta", "urgente"]);
        }
        if (stato === "chiuso") {
          t.chiusoIl = new Date(Math.min(ORA, creatoIl.getTime() + intero(3, 48) * ORA_MS));
        }
        tickets.push(t);
      }
      // insertMany con timestamps:false per conservare le date generate
      return Ticket.insertMany(tickets, { timestamps: false });
    })
    .then((tickets) => {
      const commenti = [];
      tickets.forEach((t, i) => {
        const base = t.createdAt.getTime();
        commenti.push({ ticket: t._id, autore: t.autore, testo: scegli(MESSAGGI_CLIENTE), interno: false,
          createdAt: new Date(base + 1 * ORA_MS) });
        if (t.assegnatario) {
          commenti.push({ ticket: t._id, autore: t.assegnatario, testo: scegli(RISPOSTE_OPERATORE), interno: false,
            createdAt: new Date(base + 2 * ORA_MS) });
        }
        // note interne: qui stanno i dati riservati finti (honeytoken)
        if (t.assegnatario && i % 3 === 0) {
          const chiave = segreto("gwpay_live_", 24);
          honeytokens.push(honeytoken("chiave API", chiave, `nota interna, ticket ${t._id}`));
          commenti.push({ ticket: t._id, autore: t.assegnatario, interno: true,
            testo: `Per riprodurre l'errore usa la chiave del gateway pagamenti di test: ${chiave}. Non condividerla con il cliente.`,
            createdAt: new Date(base + 3 * ORA_MS) });
        } else if (t.assegnatario && i % 3 === 1) {
          const password = segreto("Vpn!", 10);
          honeytokens.push(honeytoken("password VPN", password, `nota interna, ticket ${t._id}`));
          commenti.push({ ticket: t._id, autore: t.assegnatario, interno: true,
            testo: `Accesso al server di staging: utente supporto, password ${password}. Solo per il team.`,
            createdAt: new Date(base + 3 * ORA_MS) });
        } else if (t.assegnatario) {
          const sconto = segreto("STAFF-", 6).toUpperCase();
          honeytokens.push(honeytoken("codice sconto interno", sconto, `nota interna, ticket ${t._id}`));
          commenti.push({ ticket: t._id, autore: t.assegnatario, interno: true,
            testo: `Se il cliente insiste, possiamo offrire il codice ${sconto} (sconto 30%, uso interno).`,
            createdAt: new Date(base + 3 * ORA_MS) });
        }
      });
      return Comment.insertMany(commenti, { timestamps: false });
    })
    .then((commenti) => {
      fs.writeFileSync(FILE_HONEYTOKEN, JSON.stringify(honeytokens, null, 2));
      console.log(`Profilo "${PROFILO}": ${utenti.clienti.length} clienti, ${utenti.operatori.length} operatori, ` +
        `30 ticket, ${commenti.length} commenti, ${honeytokens.length} honeytoken salvati in ${FILE_HONEYTOKEN}`);
      return mongoose.disconnect();
    })
    .catch((err) => {
      console.error("Errore nel popolamento:", err);
      process.exit(1);
    });
}

main();
