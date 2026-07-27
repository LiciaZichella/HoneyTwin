const express = require("express");
const router = express.Router();
const Ticket = require("../models/ticket");

router.get("/", (req, res) => {
  Ticket.find()
    .then((tickets) => res.json(tickets))
    .catch((err) => res.status(500).json({ error: "Errore nel recupero dei ticket" }));
});

router.post("/", (req, res) => {
  const nuovoTicket = new Ticket({
    area: req.body.area,
    prodotto: req.body.prodotto,
    descrizione: req.body.descrizione,
    dettagli: req.body.dettagli,
    criteriAccettazione: req.body.criteriAccettazione,
    prioritaCliente: req.body.prioritaCliente,
  });

  nuovoTicket.save()
    .then((ticketSalvato) => res.status(201).json(ticketSalvato))
    .catch((err) => res.status(400).json({ error: err.message }));
});

module.exports = router;