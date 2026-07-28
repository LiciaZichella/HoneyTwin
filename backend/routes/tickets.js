const express = require("express");
const router = express.Router();
const Ticket = require("../models/ticket");
const ORE_SLA = { urgente: 4, alta: 8, media: 24, bassa: 72 };
const TRANSIZIONI = {
  aperto: ["in carico"],
  "in carico": ["in lavorazione", "aperto"],
  "in lavorazione": ["risolto"],
  risolto: ["chiuso", "in lavorazione"],
  chiuso: [],
};

router.get("/", (req, res) => {
  Ticket.find()
    .then((tickets) => res.json(tickets))
    .catch((err) => res.status(500).json({ error: "Errore nel recupero dei ticket" }));
});

router.post("/", (req, res) => {
  const slaOre = ORE_SLA[req.body.prioritaCliente];
  const scadenza = new Date(Date.now() + slaOre * 60 * 60 * 1000);

  const nuovoTicket = new Ticket({
    area: req.body.area,
    prodotto: req.body.prodotto,
    descrizione: req.body.descrizione,
    dettagli: req.body.dettagli,
    criteriAccettazione: req.body.criteriAccettazione,
    prioritaCliente: req.body.prioritaCliente,
    slaOre: slaOre,
    scadenza: scadenza,
  });

  nuovoTicket.save()
    .then((ticketSalvato) => res.status(201).json(ticketSalvato))
    .catch((err) => res.status(400).json({ error: err.message }));
});

router.get("/:id", (req, res) => {
  Ticket.findById(req.params.id)
    .then((ticket) => {
      if (!ticket) {
        return res.status(404).json({ error: "Ticket non trovato" });
      }
      res.json(ticket);
    })
    .catch((err) => res.status(400).json({ error: "Id non valido" }));
});

router.delete("/:id", (req, res) => {
  Ticket.deleteOne({ _id: req.params.id })
    .then((risultato) => {
      if (risultato.deletedCount === 0) {
        return res.status(404).json({ error: "Ticket non trovato" });
      }
      res.json({ message: "Ticket eliminato" });
    })
    .catch((err) => res.status(400).json({ error: "Id non valido" }));
});

router.patch("/:id/stato", (req, res) => {
  const nuovoStato = req.body.stato;

  Ticket.findById(req.params.id)
    .then((ticket) => {
      if (!ticket) {
        return res.status(404).json({ error: "Ticket non trovato" });
      }

      const permessi = TRANSIZIONI[ticket.stato];
      if (!permessi.includes(nuovoStato)) {
        return res.status(400).json({
          error: `Transizione da '${ticket.stato}' a '${nuovoStato}' non permessa`,
        });
      }

      ticket.stato = nuovoStato;
      if (nuovoStato === "chiuso") {
        ticket.chiusoIl = new Date();
      }

      return ticket.save().then((aggiornato) => res.json(aggiornato));
    })
    .catch((err) => res.status(400).json({ error: "Richiesta non valida" }));
});

module.exports = router;