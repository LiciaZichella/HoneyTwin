const jwt = require("jsonwebtoken");

function autentica(req, res, next) {
  const header = req.headers.authorization;
  if (!header) {
    return res.status(401).json({ error: "Token mancante" });
  }

  const token = header.split(" ")[1];

  jwt.verify(token, process.env.JWT_SECRET, (err, datiUtente) => {
    if (err) {
      return res.status(401).json({ error: "Token non valido" });
    }
    req.utente = datiUtente;
    next();
  });
}

module.exports = autentica;