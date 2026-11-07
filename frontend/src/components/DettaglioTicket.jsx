import { useState, useEffect } from "react";
import { apiFetch } from "../api";
import socket from "../socket";

const PRIORITA = ["bassa", "media", "alta", "urgente"];

function DettaglioTicket({ ticketId, utente, onIndietro }) {
  const [ticket, setTicket] = useState(null);
  const [errore, setErrore] = useState("");

  const [commenti, setCommenti] = useState([]);
  const [testoCommento, setTestoCommento] = useState("");
  const [notaInterna, setNotaInterna] = useState(false);
  const [erroreCommento, setErroreCommento] = useState("");

  const [operatori, setOperatori] = useState([]);
  const [operatoreScelto, setOperatoreScelto] = useState("");
  const [prioritaInternaScelta, setPrioritaInternaScelta] = useState("");
  const [motivoRiapertura, setMotivoRiapertura] = useState("");
  const [motivoRifiuto, setMotivoRifiuto] = useState("");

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
  }, [ticketId]); //riesegue ogni volta che l'id cambia

  useEffect(() => {
    if (isOperatorePiu) { //l'elenco degli operatori serve per la tendina di riassegnazione
      apiFetch("/api/users/operatori")
        .then((dati) => setOperatori(dati))
        .catch((err) => console.error(err));
    }
  }, [isOperatorePiu]);

  useEffect(() => {
    function suCommentoNuovo(dato) {
      if (dato.ticketId === ticketId) {
        caricaCommenti();
      }
    }
    function suTicketAggiornato() {
      caricaTicket();
    }

    socket.on("commento:nuovo", suCommentoNuovo);
    socket.on("ticket:aggiornato", suTicketAggiornato);

    return () => {
      socket.off("commento:nuovo", suCommentoNuovo);
      socket.off("ticket:aggiornato", suTicketAggiornato);
    };
  }, [ticketId]);

//richiamo le rotte e carico i dati
  function cambiaStato(nuovoStato, motivo) {
    setErrore("");
    apiFetch(`/api/tickets/${ticketId}/stato`, {
      method: "PATCH",
      body: { stato: nuovoStato, motivo: motivo },
    })
      .then(() => {
        setMotivoRifiuto("");
        caricaTicket();
      })
      .catch((err) => setErrore(err.message));
  }

  function riassegna() {
    if (!operatoreScelto) return;
    apiFetch(`/api/tickets/${ticketId}/assegna`, { 
      method: "PATCH", 
      body: { assegnatario: operatoreScelto } 
    })
      .then(() => caricaTicket())
      .catch((err) => setErrore(err.message));
  }

  function impostaPrioritaInterna() {
    if (!prioritaInternaScelta) return;
    apiFetch(`/api/tickets/${ticketId}/priorita-interna`, { 
      method: "PATCH", 
      body: { prioritaInterna: prioritaInternaScelta } 
    })
      .then(() => caricaTicket())
      .catch((err) => setErrore(err.message));
  }

  function riapri() {
    apiFetch(`/api/tickets/${ticketId}/riapri`, { 
      method: "POST", 
      body: { motivoRiapertura: motivoRiapertura } 
    })
      .then(() => { setMotivoRiapertura(""); caricaTicket(); })
      .catch((err) => setErrore(err.message));
  }

  function approvaRiapertura() {
    apiFetch(`/api/tickets/${ticketId}/approva-riapertura`, { 
      method: "PATCH" })
      .then(() => caricaTicket())
      .catch((err) => setErrore(err.message));
  }

  function eliminaTicket() {
    if (!window.confirm("Vuoi davvero eliminare questo ticket?")) return;
    apiFetch(`/api/tickets/${ticketId}`, { 
      method: "DELETE" })
      .then(() => onIndietro())
      .catch((err) => setErrore(err.message));
  }

  function inviaCommento() {
    if (testoCommento.trim() === "") return;
    apiFetch(`/api/tickets/${ticketId}/commenti`, { method: "POST", body: { testo: testoCommento, interno: notaInterna } })
      .then(() => { setTestoCommento(""); setNotaInterna(false); setErroreCommento(""); caricaCommenti(); })
      .catch((err) => setErroreCommento(err.message)); // l'errore ora si vede, non solo in console
  }

  if (errore && !ticket) { //gestione casi errori altrimenti return principale
    return (
      <div>
        <button className="bottone-secondario" onClick={onIndietro}>← Torna</button>
        <p className="errore">Errore: {errore}</p>
      </div>
    );
  }
  if (!ticket) {
    return <p>Caricamento ticket...</p>;
  }

  const isAutore =
    ticket.autore && String(ticket.autore._id) === String(utente._id);
  const isAssegnatario =
    ticket.assegnatario && String(ticket.assegnatario._id) === String(utente._id);
  const puoLavorare = isAssegnatario || isAdmin;
  // quante ore restano per riaprire liberamente (regola delle 72h)
  let oreRestanti = null;
  if (ticket.stato === "chiuso" && ticket.chiusoIl) {
    const trascorse = (Date.now() - new Date(ticket.chiusoIl).getTime()) / (1000 * 60 * 60);
    oreRestanti = 72 - trascorse; //Math.ceil arrotonderà per eccesso
  } //questo valore guida sia il messaggio (verde se c'è tempo o ambra se è scaduto) e sia il bottone riapri o richiedi apertura

  return (
    <div className="dettaglio">
      <button className="bottone-secondario torna" onClick={onIndietro}>← Torna</button>

      <div className="card dettaglio-intestazione">
        <h2>{ticket.descrizione}</h2>
        <span className={"pillola p-" + ticket.prioritaCliente}>{ticket.prioritaCliente}</span>
        {isOperatorePiu && ticket.prioritaInterna && (
          <span className={"pillola pillola-interna p-" + ticket.prioritaInterna}>
            interna: {ticket.prioritaInterna}
          </span>
        )}
        <span className="pillola">{ticket.stato}</span>
        {ticket.richiestaRiapertura && <span className="pillola p-urgente">riapertura in attesa</span>}
        {ticket.riaperture > 0 && (
          <span className="pillola p-alta">riaperto {ticket.riaperture}×</span>
        )}

        <div className="griglia-info">
          <div className="info-voce"><span>Area</span>{ticket.area}</div>
          <div className="info-voce"><span>Prodotto</span>{ticket.prodotto}</div>
          <div className="info-voce"><span>Autore</span>{ticket.autore ? ticket.autore.nome : "—"}</div>
          <div className="info-voce"><span>Assegnatario</span>{ticket.assegnatario ? ticket.assegnatario.nome : "non assegnato"}</div>
          <div className="info-voce"><span>Aperto il</span>{new Date(ticket.createdAt).toLocaleString("it-IT")}</div>
          <div className="info-voce"><span>Scadenza SLA</span>{new Date(ticket.scadenza).toLocaleString("it-IT")}</div>
          {ticket.riaperture > 0 && <div className="info-voce"><span>Riaperture</span>{ticket.riaperture}</div>}
        </div>
        {ticket.motivoRiapertura && (
          <div className="riquadro-motivo">
            <strong>Motivo dell'ultima riapertura</strong>
            <p>{ticket.motivoRiapertura}</p>
          </div>
        )}
      </div>

      <div className="card">
        <div className="sezione-titolo">Dettagli</div>
        {ticket.dettagli.length === 0 ? (
          <p className="stato-riga">Nessun dettaglio</p>
        ) : (
          <ul className="elenco-pulito">{ticket.dettagli.map((d, i) => <li key={i}>{d}</li>)}</ul>
        )}

        <div className="sezione-titolo">Criteri di accettazione</div>
        <ul className="elenco-pulito">{ticket.criteriAccettazione.map((c, i) => <li key={i}>{c}</li>)}</ul>
      </div>

      <div className="card">
        <div className="sezione-titolo">Azioni</div>
        {errore && <p className="errore">{errore}</p>}

        <div className="riga-azioni">
          {isAutore && ticket.stato === "risolto" && (
            <button onClick={() => cambiaStato("chiuso")}>Chiudi (confermo)</button>
          )}

          {isOperatorePiu && ticket.stato === "aperto" && (
            <button onClick={() => cambiaStato("in carico")}>Prendi in carico</button>
          )}
          {isOperatorePiu && ticket.stato === "in carico" && puoLavorare && (
            <>
              <button onClick={() => cambiaStato("in lavorazione")}>Avvia lavorazione</button>
              <button
                className="bottone-secondario"
                onClick={() => {
                  if (window.confirm("Vuoi rilasciare il ticket? Tornerà disponibile per altri operatori.")) {
                    cambiaStato("aperto");
                  }
                }}
              >
                Rilascia
              </button>
            </>
          )}
          {isOperatorePiu && ticket.stato === "in lavorazione" && puoLavorare && (
            <button onClick={() => cambiaStato("risolto")}>Risolvi</button>
          )}
          {isOperatorePiu && ticket.richiestaRiapertura && (
            <button onClick={approvaRiapertura}>Approva riapertura</button>
          )}
          {isAdmin && (
            <button className="bottone-secondario" onClick={eliminaTicket}>Elimina ticket</button>
          )}
        </div>
        {isAutore && ticket.stato === "risolto" && (
          <div className="nuovo-commento">
            <textarea
              placeholder="Se non va bene: quale criterio di accettazione non è soddisfatto?"
              value={motivoRifiuto}
              onChange={(e) => setMotivoRifiuto(e.target.value)}
            />
            <button
              className="bottone-secondario"
              onClick={() => cambiaStato("in lavorazione", motivoRifiuto)}
              disabled={motivoRifiuto.trim() === ""}
            >
              Non va, riapri lavorazione
            </button>
          </div>
        )}
        {isAutore && ticket.stato === "chiuso" && !ticket.richiestaRiapertura && (
          <div className="nuovo-commento">
            {oreRestanti > 0 ? (
              <p className="finestra-aperta">
                Puoi riaprire liberamente per altre {Math.ceil(oreRestanti)} ore.
              </p>
            ) : (
              <p className="finestra-scaduta">
                Sono passate più di 72 ore dalla chiusura: la riapertura dovrà essere approvata da un operatore.
              </p>
            )}
            <textarea
              placeholder="Motivo della riapertura (quale criterio non è soddisfatto)"
              value={motivoRiapertura}
              onChange={(e) => setMotivoRiapertura(e.target.value)}
            />
            <button onClick={riapri} disabled={motivoRiapertura.trim() === ""}>
              {oreRestanti > 0 ? "Riapri" : "Richiedi riapertura"}
            </button>
          </div>
        )}

        {isOperatorePiu && (ticket.stato === "in carico" || ticket.stato === "in lavorazione") && (
          <div className="riga-dinamica" style={{ marginTop: "12px" }}>
            <select value={operatoreScelto} onChange={(e) => setOperatoreScelto(e.target.value)}>
              <option value="">— riassegna a —</option>
              {operatori.map((o) => <option key={o._id} value={o._id}>{o.nome}</option>)}
            </select>
            <button className="bottone-secondario" onClick={riassegna}>Riassegna</button>
          </div>
        )}

        {isOperatorePiu && (
          <div className="riga-dinamica" style={{ marginTop: "8px" }}>
            <select value={prioritaInternaScelta} onChange={(e) => setPrioritaInternaScelta(e.target.value)}>
              <option value="">— priorità interna —</option>
              {PRIORITA.map((p) => <option key={p} value={p}>{p}</option>)}
            </select>
            <button className="bottone-secondario" onClick={impostaPrioritaInterna}>Imposta</button>
          </div>
        )}
      </div>

      <div className="card">
        <div className="sezione-titolo">Conversazione</div>
        {commenti.length === 0 ? (
          <p className="stato-riga">Nessun commento</p>
        ) : (
          commenti.map((c) => (
            <div className={c.interno ? "commento commento-interno" : "commento"} key={c._id}>
              <div className="commento-testa">
                <strong>{c.autore ? c.autore.nome : "—"}</strong> · {c.autore ? c.autore.ruolo : "—"} · {new Date(c.createdAt).toLocaleString("it-IT")}
                {c.interno && <span className="etichetta-interna">[nota interna]</span>}
              </div>
              <div>{c.testo}</div>
            </div>
          ))
        )}

        <div className="nuovo-commento">
          <textarea placeholder="Scrivi un messaggio" value={testoCommento} onChange={(e) => setTestoCommento(e.target.value)} />
          {isOperatorePiu && (
            <label className="check-interna">
              <input type="checkbox" checked={notaInterna} onChange={(e) => setNotaInterna(e.target.checked)} />
              Nota interna (solo team)
            </label>
          )}
          <button onClick={inviaCommento} disabled={testoCommento.trim() === ""}>Invia</button>
          {erroreCommento && <p className="errore">{erroreCommento}</p>}
        </div>
      </div>
    </div>
  );
}

export default DettaglioTicket;