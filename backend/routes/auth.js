const express = require("express");
const router = express.Router();
const bcrypt = require("bcrypt");
const User = require("../models/user");
const jwt = require("jsonwebtoken");
const autentica = require("../middleware/autentica");

router.get("/me", autentica, (req, res) => {
  User.findById(req.utente.id)
    .then((utente) => {
      if (!utente) {
        return res.status(404).json({ error: "Utente non trovato" });
      }
      res.json({
        _id: utente._id,
        nome: utente.nome,
        email: utente.email,
        ruolo: utente.ruolo,
        azienda: utente.azienda,
      });
    })
    .catch((err) => res.status(500).json({ error: "Errore" }));
});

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

router.post("/login", (req, res) => {
  User.findOne({ email: req.body.email })
    .then((utente) => {
      if (!utente) {
        return res.status(401).json({ error: "Credenziali non valide" });
      }

      return bcrypt.compare(req.body.password, utente.passwordHash).then((corrisponde) => {
        if (!corrisponde) {
          return res.status(401).json({ error: "Credenziali non valide" });
        }

        const token = jwt.sign(
          { id: utente._id, ruolo: utente.ruolo },
          process.env.JWT_SECRET,
          { expiresIn: "1d" }
        );

        res.json({
          token: token,
          utente: {
            _id: utente._id,
            nome: utente.nome,
            email: utente.email,
            ruolo: utente.ruolo,
            azienda: utente.azienda,
          },
        });
      });
    })
    .catch((err) => res.status(500).json({ error: "Errore nel login" }));
});

module.exports = router;