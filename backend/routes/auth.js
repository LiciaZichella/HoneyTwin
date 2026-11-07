const express = require("express");
const router = express.Router();
const bcrypt = require("bcrypt");
const User = require("../models/user");
const jwt = require("jsonwebtoken");
const autentica = require("../middleware/autentica");

router.get("/me", autentica, (req, res) => { //utile dopo un ricaricamento della pagina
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
  // stessi controlli del frontend, ripetuti sul server: il client non è mai affidabile
  const nome = (req.body.nome || "").trim();
  const email = (req.body.email || "").trim().toLowerCase();
  const password = req.body.password || "";
  if (nome === "" || !email.includes("@") || password.length < 6) {
    return res.status(400).json({ error: "Nome, email valida e password di almeno 6 caratteri sono obbligatori" });
  }
  bcrypt.hash(password, 10) //hashing, 10 è il salt rounds
    .then((hash) => {
      const nuovoUtente = new User({
        nome: nome,
        email: email,
        passwordHash: hash,
        azienda: req.body.azienda, //il ruolo non compare perchè solo admin può cambiarlo
      });
      return nuovoUtente.save();
    })
    .then((utenteSalvato) => {
      res.status(201).json({ //risposta con solo i campi sicuri
        _id: utenteSalvato._id,
        nome: utenteSalvato.nome,
        email: utenteSalvato.email,
        ruolo: utenteSalvato.ruolo,
        azienda: utenteSalvato.azienda,
      });
    })
    .catch((err) => {
      if (err.code === 11000) { //intercetta l'errore di chiave duplicata di MongoDB
        return res.status(400).json({ error: "Email già registrata" });
      }
      res.status(400).json({ error: err.message });
    });
});

router.post("/login", (req, res) => {
  User.findOne({ email: (req.body.email || "").trim().toLowerCase() }) // le email sono salvate in minuscolo
    .then((utente) => {
      if (!utente) {
        return res.status(401).json({ error: "Credenziali non valide" });
      }

      return bcrypt.compare(req.body.password || "", utente.passwordHash).then((corrisponde) => {
        if (!corrisponde) {
          return res.status(401).json({ error: "Credenziali non valide" }); //sia per errore di mail che di password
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