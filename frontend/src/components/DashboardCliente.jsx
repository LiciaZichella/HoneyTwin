import { useState, useEffect } from "react";
import { apiFetch } from "../api";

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

  // lista dei propri ticket
  const [tickets, setTickets] = useState([]);

  function caricaTickets() {
    apiFetch("/api/tickets")
      .then((dati) => setTickets(dati))
      .catch((err) => console.error(err));
  }

  useEffect(() => {
    caricaTickets();
  }, []);

  // --- handler elenchi dinamici (identici a Fase A) ---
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

  // --- invio ---
  function inviaTicket() {
    const nuovoTicket = {
      area: area,
      prodotto: prodotto,
      descrizione: descrizione,
      prioritaCliente: prioritaCliente,
      dettagli: dettagli.filter((d) => d.trim() !== ""),
      criteriAccettazione: criteriAccettazione.filter((c) => c.trim() !== ""),
    };

    apiFetch("/api/tickets", { method: "POST", body: nuovoTicket })
      .then(() => {
        setArea("");
        setProdotto("");
        setDescrizione("");
        setPrioritaCliente("");
        setDettagli([]);
        setCriteriAccettazione([""]);
        caricaTickets();
      })
      .catch((err) => console.error(err));
  }

  const formValido =
    area !== "" &&
    prodotto.trim() !== "" &&
    descrizione.trim() !== "" &&
    prioritaCliente !== "" &&
    criteriAccettazione.filter((c) => c.trim() !== "").length > 0;

  // --- contatori: derivati dai ticket, non salvati nello stato ---
  const adesso = Date.now();
  const aperti = tickets.filter((t) => t.stato === "aperto").length;
  const inLavorazione = tickets.filter((t) => t.stato === "in lavorazione").length;
  const risolti = tickets.filter((t) => t.stato === "risolto").length;
  const inRitardo = tickets.filter(
    (t) =>
      t.scadenza &&
      new Date(t.scadenza).getTime() < adesso &&
      t.stato !== "risolto" &&
      t.stato !== "chiuso"
  ).length;

  return (
    <div>
      <h2>I miei ticket</h2>

      <div>
        Aperti: {aperti} · In lavorazione: {inLavorazione} · Risolti: {risolti} · In ritardo: {inRitardo}
      </div>

      <h3>Nuovo ticket</h3>

      <select value={area} onChange={(e) => setArea(e.target.value)}>
        <option value="">— scegli area —</option>
        {AREE.map((a) => (
          <option key={a} value={a}>{a}</option>
        ))}
      </select>

      <input placeholder="Prodotto" value={prodotto} onChange={(e) => setProdotto(e.target.value)} />
      <input placeholder="Descrizione" value={descrizione} onChange={(e) => setDescrizione(e.target.value)} />

      <h4>Dettagli</h4>
      {dettagli.map((valore, i) => (
        <div key={i}>
          <input value={valore} onChange={(e) => modificaRiga(dettagli, setDettagli, i, e.target.value)} />
          <button onClick={() => rimuoviRiga(dettagli, setDettagli, i)}>Rimuovi</button>
        </div>
      ))}
      <button onClick={() => aggiungiRiga(dettagli, setDettagli)}>Aggiungi dettaglio</button>

      <h4>Criteri di accettazione</h4>
      {criteriAccettazione.map((valore, i) => (
        <div key={i}>
          <input
            value={valore}
            onChange={(e) => modificaRiga(criteriAccettazione, setCriteriAccettazione, i, e.target.value)}
          />
          <button onClick={() => rimuoviRiga(criteriAccettazione, setCriteriAccettazione, i)}>Rimuovi</button>
        </div>
      ))}
      <button onClick={() => aggiungiRiga(criteriAccettazione, setCriteriAccettazione)}>Aggiungi criterio</button>

      <select value={prioritaCliente} onChange={(e) => setPrioritaCliente(e.target.value)}>
        <option value="">— scegli priorità —</option>
        {PRIORITA.map((p) => (
          <option key={p} value={p}>{p}</option>
        ))}
      </select>

      <button onClick={inviaTicket} disabled={!formValido}>Crea ticket</button>

      <h3>Elenco</h3>
      {tickets.map((t) => (
        <div key={t._id}>
          {t.descrizione} — {t.area} / {t.prodotto} — priorità: {t.prioritaCliente} — stato: {t.stato}{" "}
          <button onClick={() => onApriTicket(t._id)}>Dettaglio</button>
        </div>
      ))}
    </div>
  );
}

export default DashboardCliente;