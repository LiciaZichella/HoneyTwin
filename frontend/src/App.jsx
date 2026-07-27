import { useState, useEffect } from 'react';

const API = "http://localhost:3000"; 
const AREE = ["scheda prodotto", "catalogo", "ordini", "reportistica", "accesso e utenti", "altro"];
const PRIORITA = ["bassa", "media", "alta", "urgente"];

function App() {
  // campi semplici: uno stato controllato per campo
  const [area, setArea] = useState("");
  const [prodotto, setProdotto] = useState("");
  const [descrizione, setDescrizione] = useState("");
  const [prioritaCliente, setPrioritaCliente] = useState("");

  // elenchi dinamici: un array nello stato ciascuno
  const [dettagli, setDettagli] = useState([]);
  const [criteriAccettazione, setCriteriAccettazione] = useState([""])

  // lista dei ticket letti dal server
  const [tickets, setTickets] = useState([]);

function caricaTickets() {
  fetch(`${API}/api/tickets`)
    .then((res) => res.json())
    .then((dati) => setTickets(dati))
    .catch((err) => console.error(err));
}

useEffect(() => {
  caricaTickets();
}, []);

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

function inviaTicket() {
    const nuovoTicket = {
      area: area,
      prodotto: prodotto,
      descrizione: descrizione,
      prioritaCliente: prioritaCliente,
      dettagli: dettagli.filter((d) => d.trim() !== ""),
      criteriAccettazione: criteriAccettazione.filter((c) => c.trim() !== ""),
    };

    fetch(`${API}/api/tickets`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(nuovoTicket),
    })
      .then((res) => res.json())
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

return (
    <div>
      <h1>Nuovo ticket</h1>

      <select value={area} onChange={(e) => setArea(e.target.value)}>
        <option value="">— scegli area —</option>
        {AREE.map((a) => (
          <option key={a} value={a}>{a}</option>
        ))}
      </select>

      <input
        placeholder="Prodotto"
        value={prodotto}
        onChange={(e) => setProdotto(e.target.value)}
      />

      <input
        placeholder="Descrizione"
        value={descrizione}
        onChange={(e) => setDescrizione(e.target.value)}
      />

      <h3>Dettagli</h3>
      {dettagli.map((valore, i) => (
        <div key={i}>
          <input
            value={valore}
            onChange={(e) => modificaRiga(dettagli, setDettagli, i, e.target.value)}
          />
          <button onClick={() => rimuoviRiga(dettagli, setDettagli, i)}>Rimuovi</button>
        </div>
      ))}
      <button onClick={() => aggiungiRiga(dettagli, setDettagli)}>Aggiungi dettaglio</button>

      <h3>Criteri di Accettazione</h3>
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

      <h2>Ticket esistenti</h2>
      {tickets.map((t) => (
        <div key={t._id}>
          {t.descrizione} — {t.area} / {t.prodotto} — priorità: {t.prioritaCliente} — stato: {t.stato}
        </div>
      ))}
    </div>
  );
}

export default App;