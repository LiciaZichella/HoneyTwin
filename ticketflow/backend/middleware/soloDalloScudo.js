// Se SEGRETO_SCUDO è impostato, un ticket si crea solo passando dallo scudo HoneyTwin,
// che aggiunge l'intestazione X-Scudo-Segreto: così il controllo del watchdog non si aggira.
// Se SEGRETO_SCUDO non è impostato (TicketFlow da solo, o la trappola) non cambia niente.
const crypto = require("crypto");

function soloDalloScudo(req, res, next) {
  const segreto = process.env.SEGRETO_SCUDO;
  if (!segreto) {
    return next();
  }
  const ricevuto = Buffer.from(req.headers["x-scudo-segreto"] || "");
  const atteso = Buffer.from(segreto);
  // confronto a tempo costante: dal tempo di risposta non si capisce quanti caratteri sono giusti
  if (ricevuto.length !== atteso.length || !crypto.timingSafeEqual(ricevuto, atteso)) {
    return res.status(403).json({ error: "I ticket si aprono solo passando dallo scudo" });
  }
  next();
}

module.exports = soloDalloScudo;