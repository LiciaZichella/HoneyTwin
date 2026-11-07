const RANK = { cliente: 1, operatore: 2, admin: 3 };

function authorize(rankMinimo) {
  return function (req, res, next) { //ricorda rankMinimo perchè clousure
    const rankUtente = RANK[req.utente.ruolo]; //re.utente.ruolo possibile grazie a autentica
    if (rankUtente < rankMinimo) {
      return res.status(403).json({ error: "Permessi insufficienti" }); //so chi sei ma non sei autorizzato
    }
    next();
  };
} //un rango superiore può fare tutto cio che puo fare quello inferiore

module.exports = authorize;