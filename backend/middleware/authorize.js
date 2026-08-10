const RANK = { cliente: 1, operatore: 2, admin: 3 };

function authorize(rankMinimo) {
  return function (req, res, next) {
    const rankUtente = RANK[req.utente.ruolo];
    if (rankUtente < rankMinimo) {
      return res.status(403).json({ error: "Permessi insufficienti" });
    }
    next();
  };
}

module.exports = authorize;