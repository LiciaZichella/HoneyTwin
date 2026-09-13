const express = require("express");
const inviaWebhook = require("../webhook");
const router = express.Router();
const Ticket = require("../models/ticket");
const autentica = require("../middleware/autentica");
const authorize = require("../middleware/authorize");
const Comment = require("../models/comment");
const ORE_SLA = { urgente: 4, alta: 8, media: 24, bassa: 72 };
const TRANSIZIONI = {
  aperto: [{ a: "in carico", chiPuo: "operatore" }],
  "in carico": [
    { a: "in lavorazione", chiPuo: "assegnatario" },
    { a: "aperto", chiPuo: "operatore" },
  ],
  "in lavorazione": [{ a: "risolto", chiPuo: "assegnatario" }],
  risolto: [
    { a: "chiuso", chiPuo: "autoreOperatore" },
    { a: "in lavorazione", chiPuo: "autoreOperatore" },
  ],
  chiuso: [],
};

router.get("/", autentica, (req, res) => {
  const filtro = {};
  let campi = ""; // tutti i campi

  if (req.utente.ruolo === "cliente") {
    filtro.autore = req.utente.id;   // solo i propri ticket
    campi = "-prioritaInterna";      // e senza la priorità interna
  }

    Ticket.find(filtro).select(campi).populate("assegnatario", "nome").sort({ createdAt: -1 })
    .then((tickets) => res.json(tickets))
    .catch((err) => res.status(500).json({ error: "Errore nel recupero dei ticket" }));
});

router.post("/", autentica, (req, res) => {
  const slaOre = ORE_SLA[req.body.prioritaCliente];
  const scadenza = new Date(Date.now() + slaOre * 60 * 60 * 1000); //conversione da ore a millisecondi

  const nuovoTicket = new Ticket({
    area: req.body.area,
    prodotto: req.body.prodotto,
    descrizione: req.body.descrizione,
    dettagli: req.body.dettagli,
    criteriAccettazione: req.body.criteriAccettazione,
    prioritaCliente: req.body.prioritaCliente,
    slaOre: slaOre,
    scadenza: scadenza,
    autore: req.utente.id, //dal payload di un JWT verificato da autentica
  });

  nuovoTicket.save()
    .then((ticketSalvato) => {
      const io = req.app.get("io");
      io.emit("ticket:creato", ticketSalvato);
      io.emit("notifica", {
        perRuolo: "operatore",
        testo: `Nuovo ticket ${ticketSalvato.prioritaCliente}: ${ticketSalvato.descrizione}`,
      });

      if (ticketSalvato.prioritaCliente === "urgente") {
        inviaWebhook(ticketSalvato); //il webhook parte solo per i ticket urgenti (non è legato alla promise della rotta)
      }

      res.status(201).json(ticketSalvato);
    })
    .catch((err) => res.status(400).json({ error: err.message }));
});

router.get("/:id", autentica, (req, res) => {
  Ticket.findById(req.params.id)
    .populate("autore", "nome email ruolo azienda")
    .populate("assegnatario", "nome email ruolo")
    .then((ticket) => {
    if (!ticket) {
        return res.status(404).json({ error: "Ticket non trovato" });
      }

      // solo l'autore del ticket o un operatore/admin possono vederne il dettaglio
      const isOperatorePiu =
        req.utente.ruolo === "operatore" || req.utente.ruolo === "admin";
      const isAutore = ticket.autore._id.toString() === req.utente.id;
      if (!isOperatorePiu && !isAutore) {
        return res.status(403).json({ error: "Non puoi vedere questo ticket" });
      }

      res.json(ticket);
    })
    .catch((err) => res.status(400).json({ error: "Id non valido" }));
});

router.delete("/:id", autentica, authorize(3), (req, res) => { //solo admin
  Ticket.deleteOne({ _id: req.params.id })
    .then((risultato) => {
      if (risultato.deletedCount === 0) {
        return res.status(404).json({ error: "Ticket non trovato" });
      }
      req.app.get("io").emit("ticket:eliminato", { _id: req.params.id });
      res.json({ message: "Ticket eliminato" });
    })
    .catch((err) => res.status(400).json({ error: "Id non valido" }));
});

router.patch("/:id/stato", autentica, (req, res) => {
  const nuovoStato = req.body.stato;

  Ticket.findById(req.params.id)
    .then((ticket) => {
      if (!ticket) {
        return res.status(404).json({ error: "Ticket non trovato" });
      }

      // 1) la transizione è strutturalmente prevista?
      const transizione = TRANSIZIONI[ticket.stato].find((t) => t.a === nuovoStato);
      if (!transizione) {
        return res.status(400).json({
          error: `Transizione da '${ticket.stato}' a '${nuovoStato}' non permessa`,
        });
      }

      // 2) chi chiede ha il permesso per QUESTA transizione?
      const isOperatorePiu =
        req.utente.ruolo === "operatore" || req.utente.ruolo === "admin";
      const isAdmin = req.utente.ruolo === "admin";
      const isAutore = ticket.autore.toString() === req.utente.id;
      const isAssegnatario =
        ticket.assegnatario && ticket.assegnatario.toString() === req.utente.id;

      let permesso = false;
      if (transizione.chiPuo === "operatore") {
        permesso = isOperatorePiu;
      } else if (transizione.chiPuo === "assegnatario") {
        permesso = isAssegnatario || isAdmin;
      } else if (transizione.chiPuo === "autoreOperatore") {
        permesso = isAutore || isOperatorePiu;
      }

      if (!permesso) {
        return res.status(403).json({ error: "Non hai i permessi per questa transizione" });
      }

      // il cliente che rimanda in lavorazione deve dire perché
      if (
        ticket.stato === "risolto" &&
        nuovoStato === "in lavorazione" &&
        !req.body.motivo
      ) {
        return res.status(400).json({
          error: "Indica quale criterio di accettazione non è soddisfatto",
        });
      }

      // 3) applico lo stato e gli effetti 
      ticket.stato = nuovoStato;
      if (ticket.stato === "in lavorazione" && req.body.motivo) {
        ticket.motivoRiapertura = req.body.motivo;
      }
      if (nuovoStato === "in carico") {
        ticket.assegnatario = req.utente.id; // chi prende in carico diventa assegnatario
      }
      if (nuovoStato === "aperto") {
        ticket.assegnatario = null; // il ticket torna libero
      }
      if (nuovoStato === "chiuso") {
        ticket.chiusoIl = new Date();
      }

      return ticket.save().then((aggiornato) => {
        const io = req.app.get("io");
        io.emit("ticket:aggiornato", aggiornato);
        io.emit("notifica", {
          perUtente: aggiornato.autore.toString(),
          testo: `Il tuo ticket "${aggiornato.descrizione}" è ora ${aggiornato.stato}`,
        });
        res.json(aggiornato);
      });
    })
    .catch((err) => res.status(400).json({ error: "Richiesta non valida" }));
});

router.patch("/:id/priorita-interna", autentica, authorize(2), (req, res) => {
  Ticket.findById(req.params.id)
    .then((ticket) => {
      if (!ticket) {
        return res.status(404).json({ error: "Ticket non trovato" });
      }
      ticket.prioritaInterna = req.body.prioritaInterna;
      return ticket.save().then((aggiornato) => {
        req.app.get("io").emit("ticket:aggiornato", aggiornato);
        res.json(aggiornato);
      });
    })
    .catch((err) => res.status(400).json({ error: "Richiesta non valida" }));
});

router.patch("/:id/assegna", autentica, authorize(2), (req, res) => {
  const User = require("../models/user");

  User.findById(req.body.assegnatario) //controlla se è veramente un operatore 
    .then((operatore) => {
      if (!operatore || operatore.ruolo !== "operatore") {
        return res.status(400).json({ error: "L'assegnatario deve essere un operatore valido" });
      }

      return Ticket.findById(req.params.id).then((ticket) => {
        if (!ticket) {
          return res.status(404).json({ error: "Ticket non trovato" });
        }
        ticket.assegnatario = req.body.assegnatario;
        return ticket.save().then((aggiornato) => {
          req.app.get("io").emit("ticket:aggiornato", aggiornato);
          res.json(aggiornato);
        });
      });
    })
    .catch((err) => res.status(400).json({ error: "Richiesta non valida" }));
});

router.post("/:id/riapri", autentica, (req, res) => {
  Ticket.findById(req.params.id)
    .then((ticket) => {
      if (!ticket) {
        return res.status(404).json({ error: "Ticket non trovato" });
      }

      // solo l'autore può riaprire
      const isAutore = ticket.autore.toString() === req.utente.id;
      if (!isAutore) {
        return res.status(403).json({ error: "Solo l'autore può riaprire il ticket" });
      }

      // si riapre solo un ticket chiuso
      if (ticket.stato !== "chiuso") {
        return res.status(400).json({ error: "Il ticket non è chiuso" });
      }

      // il motivo è sempre obbligatorio
      if (!req.body.motivoRiapertura) {
        return res.status(400).json({ error: "Il motivo della riapertura è obbligatorio" });
      }

      const oreTrascorse = (Date.now() - ticket.chiusoIl.getTime()) / (1000 * 60 * 60); //per ottenerla in ore
      ticket.motivoRiapertura = req.body.motivoRiapertura;

      if (oreTrascorse <= 72) {
        // entro 72h: riapertura immediata
        ticket.stato = "aperto";
        ticket.riaperture = ticket.riaperture + 1;
      } else {
        // oltre 72h: serve l'approvazione di un operatore
        ticket.richiestaRiapertura = true;
      }

      return ticket.save().then((aggiornato) => {
        req.app.get("io").emit("ticket:aggiornato", aggiornato);
        res.json(aggiornato);
      });
    })
    .catch((err) => res.status(400).json({ error: "Richiesta non valida" }));
});

router.patch("/:id/approva-riapertura", autentica, authorize(2), (req, res) => {
  Ticket.findById(req.params.id)
    .then((ticket) => {
      if (!ticket) {
        return res.status(404).json({ error: "Ticket non trovato" });
      }

      if (!ticket.richiestaRiapertura) {
        return res.status(400).json({ error: "Nessuna richiesta di riapertura da approvare" });
      }

      ticket.stato = "aperto";
      ticket.riaperture = ticket.riaperture + 1;
      ticket.richiestaRiapertura = false;

      return ticket.save().then((aggiornato) => {
        req.app.get("io").emit("ticket:aggiornato", aggiornato);
        res.json(aggiornato);
      });
    })
    .catch((err) => res.status(400).json({ error: "Richiesta non valida" }));
});

router.get("/:id/commenti", autentica, (req, res) => {
  Ticket.findById(req.params.id)
    .then((ticket) => {
      if (!ticket) {
        return res.status(404).json({ error: "Ticket non trovato" });
      }

      const isOperatorePiu =
        req.utente.ruolo === "operatore" || req.utente.ruolo === "admin";
      const isAutore = ticket.autore.toString() === req.utente.id;
      if (!isOperatorePiu && !isAutore) {
        return res.status(403).json({ error: "Non puoi vedere questi commenti" });
      }

      const filtro = { ticket: req.params.id };
      if (!isOperatorePiu) {
        filtro.interno = false; // il cliente vede solo i commenti pubblici
      }

      return Comment.find(filtro)
        .populate("autore", "nome ruolo")
        .then((commenti) => res.json(commenti));
    })
    .catch((err) => res.status(400).json({ error: "Richiesta non valida" }));
});

router.post("/:id/commenti", autentica, (req, res) => {
  Ticket.findById(req.params.id)
    .then((ticket) => {
      if (!ticket) {
        return res.status(404).json({ error: "Ticket non trovato" });
      }

      const isOperatorePiu =
        req.utente.ruolo === "operatore" || req.utente.ruolo === "admin";
      const isAutore = ticket.autore.toString() === req.utente.id;
      if (!isOperatorePiu && !isAutore) {
        return res.status(403).json({ error: "Non puoi commentare questo ticket" });
      }

      // il cliente non può creare note interne: interno resta false se non è operatore
      let interno = false;
      if (isOperatorePiu && req.body.interno === true) {
        interno = true;
      }

      const nuovoCommento = new Comment({
        ticket: req.params.id,
        autore: req.utente.id,
        testo: req.body.testo,
        interno: interno,
      });

      return nuovoCommento.save().then((salvato) => {
        const io = req.app.get("io");
        io.emit("commento:nuovo", {
          ticketId: req.params.id,
          interno: salvato.interno,
        });

        if (salvato.interno) {
          // nota interna: avviso solo il team
          io.emit("notifica", {
            perRuolo: "operatore",
            testo: `Nuova nota interna su "${ticket.descrizione}"`,
          });
        } else if (isOperatorePiu) {
          // risposta dell'operatore: avviso l'autore
          io.emit("notifica", {
            perUtente: ticket.autore.toString(),
            testo: `Nuova risposta sul tuo ticket "${ticket.descrizione}"`,
          });
        } else {
          // messaggio del cliente: avviso il team
          io.emit("notifica", {
            perRuolo: "operatore",
            testo: `Nuovo messaggio del cliente su "${ticket.descrizione}"`,
          });
        }

        res.status(201).json(salvato);
      });
    })
    .catch((err) => res.status(400).json({ error: "Richiesta non valida" }));
});

module.exports = router;