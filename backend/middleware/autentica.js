const jwt = require("jsonwebtoken");

function autentica(req, res, next) {
  const header = req.headers.authorization; //altrimenti non so chi sia
  if (!header) {
    return res.status(401).json({ error: "Token mancante" });
  }

  const token = header.split(" ")[1]; // prende il secondo termine dell'array che crea split cosi da non includere 'Bearer'

  jwt.verify(token, process.env.JWT_SECRET, (err, datiUtente) => { //ricalcola il segreto e confronta
    if (err) {
      return res.status(401).json({ error: "Token non valido" });
    }
    req.utente = datiUtente; //payload decodificato se la verifica riesce (contiene id,ruolo)
    next();
  });
}

module.exports = autentica;