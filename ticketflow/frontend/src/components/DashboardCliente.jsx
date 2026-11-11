import socket from "../socket";
import { useState, useEffect } from "react";
import { apiFetch, scudoFetch, SCUDO_ATTIVO } from "../api";

const AREE = ["scheda prodotto", "catalogo", "ordini", "reportistica", "accesso e utenti", "altro"];
const PRIORITA = ["bassa", "media", "alta", "urgente"];

function DashboardCliente({ onApriTicket }) {
  // campi del form
  const [area, setArea] = useState("");
  const [prodotto, setProdotto] = useState("");
  const [descrizione, setDescrizione] = useState("");
  const [prioritaCliente, setPrioritaCliente] = useState("");
  const [dettagli, setDettagli] = useState([]);
  const [criteriAccettazione, setCriteriAccettazione] = useState([""]);
  const [caricamento, setCaricamento] = useState(true);
  const [errore, setErrore] = useState("");
  const [invioInCorso, setInvioInCorso] = useState(false);
    const [messaggio, setMessaggio] = useState("");

  // lista dei propri ticket
  const [tickets, setTickets] = useState([]);

  function caricaTickets() {
    apiFetch("/api/tickets")
      .then((dati) => {
        setTickets(dati);
        setErrore("");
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

  useEffect(() => {
    function suAggiornamento() {
      caricaTickets();
    }

    socket.on("ticket:aggiornato", suAggiornamento); //al cliente messaggio solo se ticket aggiornato

    return () => {
      socket.off("ticket:aggiornato", suAggiornamento);
    };
  }, []);
  
  //handler elenchi dinamici per i dettagli e i criteri di accettazione
  function aggiungiRiga(lista, setLista) {
    setLista([...lista, ""]);
  }
  function modificaRiga(lista, setLista, indice, valore) {
    const nuova = lista.map((v, i) => (i === indice ? valore : v));
    setLista(nuova);
  }
  function rimuoviRiga(lista, setLista, indice) {
    setLista(lista.filter((v, i) => i !== indice));
  }

  // invio 
  function inviaTicket() {
    const nuovoTicket = {
      area: area,
      prodotto: prodotto,
      descrizione: descrizione,
      prioritaCliente: prioritaCliente,
      dettagli: dettagli.filter((d) => d.trim() !== ""),
      criteriAccettazione: criteriAccettazione.filter((c) => c.trim() !== ""), //elimina le righe vuote inutili
    };

    setInvioInCorso(true);
    setErrore("");
    // con lo scudo attivo il ticket passa dal watchdog; senza, va diretto a TicketFlow
    const invio = SCUDO_ATTIVO
      ? scudoFetch("/api/ingresso/ticket", { method: "POST", body: nuovoTicket })
      : apiFetch("/api/tickets", { method: "POST", body: nuovoTicket }).then(() => ({ reazione: "nessuna" }));

    invio
      .then((esito) => {
        if (esito.reazione === "blocca") {
          setErrore(esito.messaggio_operatore || "Il ticket non è stato accettato.");
          setInvioInCorso(false);
          return;
        }
        setArea("");
        setProdotto("");
        setDescrizione("");
        setPrioritaCliente("");
        setDettagli([]);
        setCriteriAccettazione([""]);
        caricaTickets();
        setInvioInCorso(false);
        setMessaggio("Ticket creato correttamente");
        setTimeout(() => setMessaggio(""), 4000);
      })
      .catch((err) => {
        setErrore(err.message);
        setInvioInCorso(false);
      });
  }

  const formValido =
    area !== "" &&
    prodotto.trim() !== "" && //trim esclude le stringe fatte solo di spazi
    descrizione.trim() !== "" &&
    prioritaCliente !== "" &&
    criteriAccettazione.filter((c) => c.trim() !== "").length > 0;

  // contatori: derivati dai ticket, non salvati nello stato
  const adesso = Date.now();
  const aperti = tickets.filter((t) => t.stato === "aperto").length;
  const inLavorazione = tickets.filter((t) => t.stato === "in lavorazione").length;
  const risolti = tickets.filter((t) => t.stato === "risolto").length;
  const inRitardo = tickets.filter(
    (t) =>
      t.scadenza &&
      new Date(t.scadenza).getTime() < adesso && //le date viaggiano come JSON e arrivano in stringhe da riconvertire
      t.stato !== "risolto" &&
      t.stato !== "chiuso"
  ).length;

    return (
    <div className="dashboard-cliente">
      <div className="colonna-form">
        <div className="card">
          <h2>Nuovo ticket</h2>

          <div className="campo">
            <label>Area</label>
            <select value={area} onChange={(e) => setArea(e.target.value)}>
              <option value="">— scegli area —</option>
              {AREE.map((a) => <option key={a} value={a}>{a}</option>)}
            </select>
          </div>

          <div className="campo">
            <label>Prodotto</label>
            <input value={prodotto} onChange={(e) => setProdotto(e.target.value)} />
          </div>

          <div className="campo">
            <label>Descrizione</label>
            <textarea
              placeholder="Descrivi il problema in una o due frasi"
              value={descrizione}
              onChange={(e) => setDescrizione(e.target.value)}
            />
          </div>

          <div className="sezione-titolo">Dettagli</div>
          {dettagli.map((valore, i) => (
            <div className="riga-dinamica" key={i}>
              <input value={valore} onChange={(e) => modificaRiga(dettagli, setDettagli, i, e.target.value)} />
              <button className="bottone-secondario" onClick={() => rimuoviRiga(dettagli, setDettagli, i)}>×</button>
            </div>
          ))}
          <button className="bottone-secondario" onClick={() => aggiungiRiga(dettagli, setDettagli)}>+ Aggiungi dettaglio</button>

          <div className="sezione-titolo">Criteri di accettazione</div>
          {criteriAccettazione.map((valore, i) => (
            <div className="riga-dinamica" key={i}>
              <input value={valore} onChange={(e) => modificaRiga(criteriAccettazione, setCriteriAccettazione, i, e.target.value)} />
              <button className="bottone-secondario" onClick={() => rimuoviRiga(criteriAccettazione, setCriteriAccettazione, i)}>×</button>
            </div>
          ))}
          <button className="bottone-secondario" onClick={() => aggiungiRiga(criteriAccettazione, setCriteriAccettazione)}>+ Aggiungi criterio</button>

          <div className="campo" style={{ marginTop: "16px" }}>
            <label>Priorità</label>
            <select value={prioritaCliente} onChange={(e) => setPrioritaCliente(e.target.value)}>
              <option value="">— scegli priorità —</option>
              {PRIORITA.map((p) => <option key={p} value={p}>{p}</option>)}
            </select>
          </div>

          <button onClick={inviaTicket} disabled={!formValido || invioInCorso}>
            {invioInCorso ? "Creazione..." : "Crea ticket"}
          </button>
          {messaggio && <p className="messaggio-ok">{messaggio}</p>}
        </div>
      </div>

      <div className="colonna-lista">
        <div className="contatori">
          <div className="contatore"><strong>{aperti}</strong>Aperti</div>
          <div className="contatore"><strong>{inLavorazione}</strong>In lavorazione</div>
          <div className="contatore"><strong>{risolti}</strong>Risolti</div>
          <div className="contatore"><strong>{inRitardo}</strong>In ritardo</div>
        </div>

        <h2>I miei ticket</h2>
        {errore && <p className="errore">{errore}</p>}
        {caricamento && <p className="stato-riga">Caricamento...</p>}
        {caricamento ? null : tickets.length === 0 ? ( /* il messaggio "nessun ticket" solo a caricamento finito */
          <p className="stato-riga">Non hai ancora ticket. Compila il form qui a fianco per aprirne uno.</p>
        ) : (
          tickets.map((t) => (
            <div className="scheda scheda-lista" key={t._id} onClick={() => onApriTicket(t._id)}>
              <p className="scheda-titolo">{t.descrizione}</p>
              <span className={"pillola p-" + t.prioritaCliente}>{t.prioritaCliente}</span>
              <span className="pillola">{t.stato}</span>
              {t.richiestaRiapertura && (
                <span className="pillola p-urgente">riapertura in attesa</span>
              )}
              <p className="scheda-meta">{t.area} / {t.prodotto}</p>
              {t.stato === "chiuso" && !t.richiestaRiapertura && t.chiusoIl && (
                <p className="finestra-riga">
                  {(Date.now() - new Date(t.chiusoIl).getTime()) / (1000 * 60 * 60) < 72
                    ? "Riapribile liberamente"
                    : "Riapertura soggetta ad approvazione"}
                </p>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  );
}

export default DashboardCliente;