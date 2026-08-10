const express = require("express");
const router = express.Router();
const bcrypt = require("bcrypt");
const User = require("../models/user");

router.post("/register", (req, res) => {
  bcrypt.hash(req.body.password, 10)
    .then((hash) => {
      const nuovoUtente = new User({
        nome: req.body.nome,
        email: req.body.email,
        passwordHash: hash,
        azienda: req.body.azienda,
      });
      return nuovoUtente.save();
    })
    .then((utenteSalvato) => {
      res.status(201).json({
        _id: utenteSalvato._id,
        nome: utenteSalvato.nome,
        email: utenteSalvato.email,
        ruolo: utenteSalvato.ruolo,
        azienda: utenteSalvato.azienda,
      });
    })
    .catch((err) => {
      if (err.code === 11000) {
        return res.status(400).json({ error: "Email già registrata" });
      }
      res.status(400).json({ error: err.message });
    });
});

module.exports = router;