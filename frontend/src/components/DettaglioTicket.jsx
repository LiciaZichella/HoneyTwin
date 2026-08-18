import { useState, useEffect } from "react";
import { apiFetch } from "../api";

function DettaglioTicket({ ticketId, utente, onIndietro }) {
  const [ticket, setTicket] = useState(null);
  const [errore, setErrore] = useState("");

  function caricaTicket() {
    apiFetch(`/api/tickets/${ticketId}`)
      .then((dati) => setTicket(dati))
      .catch((err) => setErrore(err.message));
  }

  useEffect(() => {
    caricaTicket();
  }, [ticketId]);

  if (errore) {
    return (
      <div>
        <button onClick={onIndietro}>← Torna</button>
        <p>Errore: {errore}</p>
      </div>
    );
  }

  if (!ticket) {
    return <p>Caricamento ticket...</p>;
  }

  return (
    <div>
      <button onClick={onIndietro}>← Torna</button>

      <h2>{ticket.descrizione}</h2>

      <div>Stato: {ticket.stato}</div>
      <div>Area: {ticket.area} — Prodotto: {ticket.prodotto}</div>
      <div>Priorità cliente: {ticket.prioritaCliente}</div>
      {(utente.ruolo === "operatore" || utente.ruolo === "admin") && (
        <div>Priorità interna: {ticket.prioritaInterna || "—"}</div>
      )}
      <div>Autore: {ticket.autore ? ticket.autore.nome : "—"}</div>
      <div>Assegnatario: {ticket.assegnatario ? ticket.assegnatario.nome : "non assegnato"}</div>
      <div>Aperto il: {new Date(ticket.createdAt).toLocaleString()}</div>
      <div>Scadenza SLA: {new Date(ticket.scadenza).toLocaleString()}</div>
      {ticket.riaperture > 0 && <div>Riaperture: {ticket.riaperture}</div>}

      <h3>Dettagli</h3>
      {ticket.dettagli.length === 0 ? (
        <p>Nessun dettaglio</p>
      ) : (
        <ul>
          {ticket.dettagli.map((d, i) => (
            <li key={i}>{d}</li>
          ))}
        </ul>
      )}

      <h3>Criteri di accettazione</h3>
      <ul>
        {ticket.criteriAccettazione.map((c, i) => (
          <li key={i}>{c}</li>
        ))}
      </ul>

      {/* parte 2: sezione azioni per ruolo/stato */}
      {/* parte 3: conversazione (commenti) */}
    </div>
  );
}

export default DettaglioTicket;