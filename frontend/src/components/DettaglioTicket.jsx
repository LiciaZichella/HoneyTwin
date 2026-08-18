import { useState, useEffect } from "react";
import { apiFetch } from "../api";

const PRIORITA = ["bassa", "media", "alta", "urgente"];

function DettaglioTicket({ ticketId, utente, onIndietro }) {
  const [ticket, setTicket] = useState(null);
  const [errore, setErrore] = useState("");

  const [commenti, setCommenti] = useState([]);
  const [testoCommento, setTestoCommento] = useState("");
  const [notaInterna, setNotaInterna] = useState(false);

  const [operatori, setOperatori] = useState([]);
  const [operatoreScelto, setOperatoreScelto] = useState("");
  const [prioritaInternaScelta, setPrioritaInternaScelta] = useState("");
  const [motivoRiapertura, setMotivoRiapertura] = useState("");

  const isOperatorePiu = utente.ruolo === "operatore" || utente.ruolo === "admin";
  const isAdmin = utente.ruolo === "admin";

  function caricaTicket() {
    apiFetch(`/api/tickets/${ticketId}`)
      .then((dati) => setTicket(dati))
      .catch((err) => setErrore(err.message));
  }

  function caricaCommenti() {
    apiFetch(`/api/tickets/${ticketId}/commenti`)
      .then((dati) => setCommenti(dati))
      .catch((err) => console.error(err));
  }

  useEffect(() => {
    caricaTicket();
    caricaCommenti();
  }, [ticketId]);

  useEffect(() => {
    if (isOperatorePiu) {
      apiFetch("/api/users/operatori")
        .then((dati) => setOperatori(dati))
        .catch((err) => console.error(err));
    }
  }, [isOperatorePiu]);

  function cambiaStato(nuovoStato) {
    setErrore("");
    apiFetch(`/api/tickets/${ticketId}/stato`, { method: "PATCH", body: { stato: nuovoStato } })
      .then(() => caricaTicket())
      .catch((err) => setErrore(err.message));
  }

  function riassegna() {
    if (!operatoreScelto) return;
    apiFetch(`/api/tickets/${ticketId}/assegna`, { method: "PATCH", body: { assegnatario: operatoreScelto } })
      .then(() => caricaTicket())
      .catch((err) => setErrore(err.message));
  }

  function impostaPrioritaInterna() {
    if (!prioritaInternaScelta) return;
    apiFetch(`/api/tickets/${ticketId}/priorita-interna`, { method: "PATCH", body: { prioritaInterna: prioritaInternaScelta } })
      .then(() => caricaTicket())
      .catch((err) => setErrore(err.message));
  }

  function riapri() {
    apiFetch(`/api/tickets/${ticketId}/riapri`, { method: "POST", body: { motivoRiapertura: motivoRiapertura } })
      .then(() => { setMotivoRiapertura(""); caricaTicket(); })
      .catch((err) => setErrore(err.message));
  }

  function approvaRiapertura() {
    apiFetch(`/api/tickets/${ticketId}/approva-riapertura`, { method: "PATCH" })
      .then(() => caricaTicket())
      .catch((err) => setErrore(err.message));
  }

  function eliminaTicket() {
    if (!window.confirm("Vuoi davvero eliminare questo ticket?")) return;
    apiFetch(`/api/tickets/${ticketId}`, { method: "DELETE" })
      .then(() => onIndietro())
      .catch((err) => setErrore(err.message));
  }

  function inviaCommento() {
    if (testoCommento.trim() === "") return;
    apiFetch(`/api/tickets/${ticketId}/commenti`, { method: "POST", body: { testo: testoCommento, interno: notaInterna } })
      .then(() => { setTestoCommento(""); setNotaInterna(false); caricaCommenti(); })
      .catch((err) => console.error(err));
  }

  if (errore && !ticket) {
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

  const isAutore = ticket.autore && ticket.autore._id === utente._id;
  const isAssegnatario = ticket.assegnatario && ticket.assegnatario._id === utente._id;
  const puoLavorare = isAssegnatario || isAdmin;

  return (
    <div>
      <button onClick={onIndietro}>← Torna</button>

      <h2>{ticket.descrizione}</h2>
      <div>Stato: {ticket.stato}</div>
      <div>Area: {ticket.area} — Prodotto: {ticket.prodotto}</div>
      <div>Priorità cliente: {ticket.prioritaCliente}</div>
      {isOperatorePiu && <div>Priorità interna: {ticket.prioritaInterna || "—"}</div>}
      <div>Autore: {ticket.autore ? ticket.autore.nome : "—"}</div>
      <div>Assegnatario: {ticket.assegnatario ? ticket.assegnatario.nome : "non assegnato"}</div>
      <div>Aperto il: {new Date(ticket.createdAt).toLocaleString()}</div>
      <div>Scadenza SLA: {new Date(ticket.scadenza).toLocaleString()}</div>
      {ticket.riaperture > 0 && <div>Riaperture: {ticket.riaperture}</div>}
      {ticket.richiestaRiapertura && <div><strong>Richiesta di riapertura in attesa</strong></div>}

      <h3>Dettagli</h3>
      {ticket.dettagli.length === 0 ? <p>Nessun dettaglio</p> : (
        <ul>{ticket.dettagli.map((d, i) => <li key={i}>{d}</li>)}</ul>
      )}

      <h3>Criteri di accettazione</h3>
      <ul>{ticket.criteriAccettazione.map((c, i) => <li key={i}>{c}</li>)}</ul>

      {errore && <p style={{ color: "red" }}>{errore}</p>}

      <h3>Azioni</h3>

      {isAutore && ticket.stato === "risolto" && (
        <div>
          <button onClick={() => cambiaStato("chiuso")}>Chiudi (confermo)</button>
          <button onClick={() => cambiaStato("in lavorazione")}>Riapri lavorazione (non va)</button>
        </div>
      )}

      {isAutore && ticket.stato === "chiuso" && (
        <div>
          <textarea
            placeholder="Motivo della riapertura (quale criterio non è soddisfatto)"
            value={motivoRiapertura}
            onChange={(e) => setMotivoRiapertura(e.target.value)}
          />
          <button onClick={riapri} disabled={motivoRiapertura.trim() === ""}>Riapri</button>
        </div>
      )}

      {isOperatorePiu && ticket.stato === "aperto" && (
        <button onClick={() => cambiaStato("in carico")}>Prendi in carico</button>
      )}
      {isOperatorePiu && ticket.stato === "in carico" && puoLavorare && (
        <div>
          <button onClick={() => cambiaStato("in lavorazione")}>Avvia lavorazione</button>
          <button onClick={() => cambiaStato("aperto")}>Rilascia</button>
        </div>
      )}
      {isOperatorePiu && ticket.stato === "in lavorazione" && puoLavorare && (
        <button onClick={() => cambiaStato("risolto")}>Risolvi</button>
      )}

      {isOperatorePiu && (ticket.stato === "in carico" || ticket.stato === "in lavorazione") && (
        <div>
          <select value={operatoreScelto} onChange={(e) => setOperatoreScelto(e.target.value)}>
            <option value="">— scegli operatore —</option>
            {operatori.map((o) => <option key={o._id} value={o._id}>{o.nome}</option>)}
          </select>
          <button onClick={riassegna}>Riassegna</button>
        </div>
      )}

      {isOperatorePiu && (
        <div>
          <select value={prioritaInternaScelta} onChange={(e) => setPrioritaInternaScelta(e.target.value)}>
            <option value="">— priorità interna —</option>
            {PRIORITA.map((p) => <option key={p} value={p}>{p}</option>)}
          </select>
          <button onClick={impostaPrioritaInterna}>Imposta priorità interna</button>
        </div>
      )}

      {isOperatorePiu && ticket.richiestaRiapertura && (
        <button onClick={approvaRiapertura}>Approva riapertura</button>
      )}

      {isAdmin && <button onClick={eliminaTicket}>Elimina ticket</button>}

      <h3>Conversazione</h3>
      {commenti.length === 0 ? <p>Nessun commento</p> : (
        commenti.map((c) => (
          <div key={c._id} style={{ background: c.interno ? "#fff3cd" : "transparent", padding: "4px", marginBottom: "4px" }}>
            <strong>{c.autore ? c.autore.nome : "—"}</strong> ({c.autore ? c.autore.ruolo : "—"}) — {new Date(c.createdAt).toLocaleString()}
            {c.interno && <em> [nota interna]</em>}
            <div>{c.testo}</div>
          </div>
        ))
      )}

      <div>
        <textarea placeholder="Scrivi un messaggio" value={testoCommento} onChange={(e) => setTestoCommento(e.target.value)} />
        {isOperatorePiu && (
          <label>
            <input type="checkbox" checked={notaInterna} onChange={(e) => setNotaInterna(e.target.checked)} />
            Nota interna (solo team)
          </label>
        )}
        <button onClick={inviaCommento} disabled={testoCommento.trim() === ""}>Invia</button>
      </div>
    </div>
  );
}

export default DettaglioTicket;