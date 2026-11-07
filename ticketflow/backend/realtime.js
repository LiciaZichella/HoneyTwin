const jwt = require("jsonwebtoken");

// Stanze Socket.IO: ogni evento arriva solo a chi ha il diritto di vederlo.
// - "staff": operatori e admin
// - "utente:<id>": il singolo utente (per esempio l'autore di un ticket)
const STAFF = "staff";

function stanzaUtente(id) {
  return "utente:" + String(id);
}

// collega l'autenticazione JWT alle connessioni Socket.IO
function configuraSocket(io) {
  io.use((socket, next) => {
    const token = socket.handshake.auth && socket.handshake.auth.token;
    if (!token) {
      return next(new Error("Token mancante"));
    }
    jwt.verify(token, process.env.JWT_SECRET, (err, datiUtente) => {
      if (err) {
        return next(new Error("Token non valido"));
      }
      socket.data.utente = datiUtente; // { id, ruolo }
      next();
    });
  });

  io.on("connection", (socket) => {
    const { id, ruolo } = socket.data.utente;
    socket.join(stanzaUtente(id));
    if (ruolo === "operatore" || ruolo === "admin") {
      socket.join(STAFF);
    }
    console.log("Client connesso:", socket.id, ruolo);
    socket.on("disconnect", () => {
      console.log("Client disconnesso:", socket.id);
    });
  });
}

// al team: tutto il ticket; all'autore: solo identificativo e stato,
// così il cliente non riceve campi riservati come la priorità interna
function emettiTicket(io, evento, ticket) {
  io.to(STAFF).emit(evento, ticket);
  if (ticket.autore) {
    const autoreId = ticket.autore._id || ticket.autore;
    io.to(stanzaUtente(autoreId)).emit(evento, { _id: ticket._id, stato: ticket.stato });
  }
}

function notificaStaff(io, testo) {
  io.to(STAFF).emit("notifica", { perRuolo: "operatore", testo: testo });
}

function notificaUtente(io, utenteId, testo) {
  io.to(stanzaUtente(utenteId)).emit("notifica", { perUtente: String(utenteId), testo: testo });
}

module.exports = { configuraSocket, emettiTicket, notificaStaff, notificaUtente, STAFF, stanzaUtente };
