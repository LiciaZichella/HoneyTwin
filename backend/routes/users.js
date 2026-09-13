const express = require("express");
const router = express.Router();
const User = require("../models/user");
const autentica = require("../middleware/autentica");
const authorize = require("../middleware/authorize");

// elenco completo utenti — solo Admin
router.get("/", autentica, authorize(3), (req, res) => {
  User.find().select("-passwordHash")
    .then((utenti) => res.json(utenti))
    .catch((err) => res.status(500).json({ error: "Errore nel recupero degli utenti" }));
});

// per la tendina di riassegnazione ticket, solo Admin e Operatore(serve a loro per la tendina di riassegnazione ticket)
router.get("/operatori", autentica, authorize(2), (req, res) => {
  User.find({ ruolo: "operatore" }).select("nome email")
    .then((operatori) => res.json(operatori))
    .catch((err) => res.status(500).json({ error: "Errore" }));
});

// cambio ruolo — solo Admin
router.patch("/:id/ruolo", autentica, authorize(3), (req, res) => {
  if (req.params.id === req.utente.id) { // se l'unico admin si declassase il sistema rimarrebbe senza amministratore
    return res.status(400).json({ error: "Non puoi cambiare il tuo stesso ruolo" });
  }
  User.findById(req.params.id)
    .then((utente) => {
      if (!utente) {
        return res.status(404).json({ error: "Utente non trovato" });
      }
      utente.ruolo = req.body.ruolo;
      return utente.save().then((aggiornato) =>
        res.json({
          _id: aggiornato._id,
          nome: aggiornato.nome,
          email: aggiornato.email,
          ruolo: aggiornato.ruolo,
          azienda: aggiornato.azienda,
        })
      );
    })
    .catch((err) => res.status(400).json({ error: "Richiesta non valida" }));
});

// eliminazione — solo Admin
router.delete("/:id", autentica, authorize(3), (req, res) => {
  if (req.params.id === req.utente.id) {
    return res.status(400).json({ error: "Non puoi eliminare te stesso" });
  }
  User.deleteOne({ _id: req.params.id })
    .then((risultato) => {
      if (risultato.deletedCount === 0) {
        return res.status(404).json({ error: "Utente non trovato" });
      }
      res.json({ message: "Utente eliminato" });
    })
    .catch((err) => res.status(400).json({ error: "Richiesta non valida" }));
});

module.exports = router;