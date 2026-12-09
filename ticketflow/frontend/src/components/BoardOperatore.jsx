import socket from "../socket";
import { useState, useEffect } from "react";
import { apiFetch, scudoFetch, SCUDO_ATTIVO } from "../api";

const COLONNE = ["aperto", "in carico", "in lavorazione", "risolto", "chiuso"];

function BoardOperatore({ onApriTicket, utente }) {
  const [tickets, setTickets] = useState([]);
  const [caricamento, setCaricamento] = useState(true);
  const [azioneInCorso, setAzioneInCorso] = useState(false);
  const [errore, setErrore] = useState("");
  
  // pannello "Chiedi all'assistente" (scudo)
  const [domanda, setDomanda] = useState("");
  const [rispostaAssistente, setRispostaAssistente] = useState(null);
  const [assistenteInCorso, setAssistenteInCorso] = useState(false);
  const [erroreAssistente, setErroreAssistente] = useState("");

  function caricaTickets() {
    apiFetch("/api/tickets")
      .then((dati) => {
        setTickets(dati);
        setCaricamento(false);
      })
      .catch((err) => {
        setErrore(err.message);
        setCaricamento(false);
      });
  }

  useEffect(() => {
    caricaTickets();
  }, []);

  useEffect(() => { //due useEffect separati perchè questo gestisce una risorsa esterna e la sua pulizia
    function suTicketCreato() {
      caricaTickets();
    }
    function suTicketAggiornato() {
      caricaTickets();
    }
    function suTicketEliminato() {
      caricaTickets();
    }
    
    socket.on("ticket:eliminato", suTicketEliminato);
    socket.on("ticket:creato", suTicketCreato);
    socket.on("ticket:aggiornato", suTicketAggiornato);

    // pulizia: quando il componente sparisce, tolgo i listener 
    return () => {
      socket.off("ticket:creato", suTicketCreato);
      socket.off("ticket:aggiornato", suTicketAggiornato);
      socket.off("ticket:eliminato", suTicketEliminato);
    };
  }, []);

  function cambiaStato(id, nuovoStato) { //se un'azione è in corso la funzione esce, protezione dal doppio click
    if (azioneInCorso) return;
    setAzioneInCorso(true);
    setErrore("");
    apiFetch(`/api/tickets/${id}/stato`, {
      method: "PATCH",
      body: { stato: nuovoStato },
    })
      .then(() => {
        caricaTickets();
        setAzioneInCorso(false);
      })
      .catch((err) => {
        setErrore(err.message);
        setAzioneInCorso(false);
      });
    }

    function approvaRiapertura(id) {
      if (azioneInCorso) return; setAzioneInCorso(true);
    apiFetch(`/api/tickets/${id}/approva-riapertura`, { method: "PATCH" })
      .then(() => {caricaTickets(); 
      setAzioneInCorso(false); })
      .catch((err) => { setErrore(err.message); setAzioneInCorso(false); });
  }
  
  function chiediAssistente() {
    if (assistenteInCorso || domanda.trim() === "") return;
    setAssistenteInCorso(true);
    setErroreAssistente("");
    setRispostaAssistente(null);
    scudoFetch("/api/assistente", { method: "POST", body: { testo: domanda } })
      .then((r) => {
        setRispostaAssistente(r);
        setAssistenteInCorso(false);
      })
      .catch((err) => {
        setErroreAssistente(err.message);
        setAssistenteInCorso(false);
      });
  }

  const adesso = Date.now();
  function inRitardo(t) {
    return (
      t.scadenza &&
      new Date(t.scadenza).getTime() < adesso &&
      t.stato !== "risolto" &&
      t.stato !== "chiuso"
    );
  }

  // solo l'assegnatario (o un admin) può avanzare oltre "in carico"
    function sonoAssegnatario(t) {
    return (
      (t.assegnatario && String(t.assegnatario._id) === String(utente._id)) ||
      utente.ruolo === "admin"
    );
  }

  // contatori su tutti i ticket
  const aperti = tickets.filter((t) => t.stato === "aperto").length;
  const inCarico = tickets.filter((t) => t.stato === "in carico").length;
  const inLavorazione = tickets.filter((t) => t.stato === "in lavorazione").length;
  const risolti = tickets.filter((t) => t.stato === "risolto").length;
  const ritardo = tickets.filter((t) => inRitardo(t)).length;
  const urgenti = tickets.filter((t) => t.prioritaCliente === "urgente").length;

    // da "in carico" a "in-carico" per comporre i nomi di classe
  function classeStato(stato) {
    return stato.replace(/ /g, "-");
  }//così il colore della colonna e il filo laterale dipendono dallo stato e si puo comporre 'col-' + classeStato(stato), es: col-in-carico

  return (
    <div>
      <h2>Board operatore</h2>
      {errore && <p className="errore">{errore}</p>}
      {caricamento && <p className="stato-riga">Caricamento ticket...</p>}

      <div className="contatori">
        <div className="contatore"><strong>{aperti}</strong>Aperti</div>
        <div className="contatore"><strong>{inCarico}</strong>In carico</div>
        <div className="contatore"><strong>{inLavorazione}</strong>In lavorazione</div>
        <div className="contatore"><strong>{risolti}</strong>Risolti</div>
        <div className="contatore"><strong>{ritardo}</strong>In ritardo</div>
        <div className="contatore"><strong>{urgenti}</strong>Urgenti</div>
      </div>

      {SCUDO_ATTIVO && (
        <div className="card pannello-assistente">
          <h3>Chiedi all'assistente</h3>
          <textarea
            placeholder="Es. riassumi i ticket aperti"
            value={domanda}
            onChange={(e) => setDomanda(e.target.value)}
          />
          <div className="riga-azioni">
            <button onClick={chiediAssistente} disabled={assistenteInCorso || domanda.trim() === ""}>
              {assistenteInCorso ? "Sto chiedendo..." : "Chiedi"}
            </button>
          </div>
          {erroreAssistente && <p className="errore">{erroreAssistente}</p>}
          {rispostaAssistente && (
            <div>
              <p style={{ whiteSpace: "pre-wrap" }}>{rispostaAssistente.testo}</p>
              {rispostaAssistente.chiamate_negate && rispostaAssistente.chiamate_negate.length > 0 && (
                <p className="scheda-meta">
                  {rispostaAssistente.chiamate_negate.length} azione/i bloccate dal guardiano
                </p>
              )}
            </div>
          )}
        </div>
      )}
      <div className="board">
        {COLONNE.map((stato) => (
          <div className="colonna" key={stato}>
            <div className={"colonna-titolo col-" + classeStato(stato)}>
              {stato} · {tickets.filter((t) => t.stato === stato).length}
            </div>

            {tickets.filter((t) => t.stato === stato).length === 0 && !caricamento && (
              <p className="colonna-vuota">Nessun ticket</p>
            )}
            {tickets
              .filter((t) => t.stato === stato)
              .map((t) => (
                <div
                  className={
                    "scheda bordo-" + classeStato(stato) +
                    (t.richiestaRiapertura ? " attesa-riapertura" : "")
                  }
                  key={t._id}
                >
                  <p className="scheda-titolo">{t.descrizione}</p>

                  <span className={"pillola p-" + t.prioritaCliente}>{t.prioritaCliente}</span>
                  {t.prioritaInterna && (
                    <span className={"pillola pillola-interna p-" + t.prioritaInterna}>
                      interna: {t.prioritaInterna}
                    </span>
                  )}
                  {inRitardo(t) && <span className="pillola p-ritardo">in ritardo</span>}
                  {t.riaperture > 0 && (
                    <span className="pillola p-alta">riaperto {t.riaperture}×</span>
                  )}

                  {t.richiestaRiapertura && t.motivoRiapertura && (
                    <p className="motivo-scheda">
                      <strong>Motivo:</strong> {t.motivoRiapertura}
                    </p>
                  )}

                  <p className="scheda-meta">
                    {t.area} / {t.prodotto} — {t.assegnatario ? t.assegnatario.nome : "non assegnato"}
                  </p>

                  <div className="riga-azioni">
                    {t.stato === "aperto" && (
                      <button disabled={azioneInCorso} onClick={() => cambiaStato(t._id, "in carico")}>Prendi in carico</button>
                    )}
                    {t.stato === "in carico" && sonoAssegnatario(t) && (
                      <button disabled={azioneInCorso} onClick={() => cambiaStato(t._id, "in lavorazione")}>Avvia</button>
                    )}
                    {t.stato === "in lavorazione" && sonoAssegnatario(t) && (
                      <button disabled={azioneInCorso} onClick={() => cambiaStato(t._id, "risolto")}>Risolvi</button>
                    )}
                    {t.richiestaRiapertura && (
                      <button disabled={azioneInCorso} onClick={() => approvaRiapertura(t._id)}>Approva riapertura</button>
                    )}
                    <button className="bottone-secondario" onClick={() => onApriTicket(t._id)}>Dettaglio</button>
                  </div>
                </div>
              ))}
          </div>
        ))}
      </div>
    </div>
  );
}

export default BoardOperatore;