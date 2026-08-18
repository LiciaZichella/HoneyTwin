import { useState, useEffect } from "react";
import { apiFetch } from "../api";

const COLONNE = ["aperto", "in carico", "in lavorazione", "risolto", "chiuso"];

function BoardOperatore({ onApriTicket, utente }) {
  const [tickets, setTickets] = useState([]);

  function caricaTickets() {
    apiFetch("/api/tickets")
      .then((dati) => setTickets(dati))
      .catch((err) => console.error(err));
  }

  useEffect(() => {
    caricaTickets();
  }, []);

  function cambiaStato(id, nuovoStato) {
    apiFetch(`/api/tickets/${id}/stato`, {
      method: "PATCH",
      body: { stato: nuovoStato },
    })
      .then(() => caricaTickets())
      .catch((err) => console.error(err));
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
    return (t.assegnatario && t.assegnatario._id === utente._id) || utente.ruolo === "admin";
  }

  // contatori su tutti i ticket
  const aperti = tickets.filter((t) => t.stato === "aperto").length;
  const inCarico = tickets.filter((t) => t.stato === "in carico").length;
  const inLavorazione = tickets.filter((t) => t.stato === "in lavorazione").length;
  const risolti = tickets.filter((t) => t.stato === "risolto").length;
  const ritardo = tickets.filter((t) => inRitardo(t)).length;
  const urgenti = tickets.filter((t) => t.prioritaCliente === "urgente").length;

  return (
    <div>
      <h2>Board operatore</h2>

      <div>
        Aperti: {aperti} · In carico: {inCarico} · In lavorazione: {inLavorazione} ·
        Risolti: {risolti} · In ritardo: {ritardo} · Urgenti: {urgenti}
      </div>

      <div style={{ display: "flex", gap: "16px", alignItems: "flex-start" }}>
        {COLONNE.map((stato) => (
          <div key={stato} style={{ flex: 1 }}>
            <h3>{stato}</h3>

            {tickets
              .filter((t) => t.stato === stato)
              .map((t) => (
                <div key={t._id} style={{ border: "1px solid #ccc", padding: "8px", marginBottom: "8px" }}>
                  <div>{t.descrizione}</div>
                  <div>{t.area} / {t.prodotto}</div>
                  <div>priorità cliente: {t.prioritaCliente}</div>
                  <div>priorità interna: {t.prioritaInterna || "—"}</div>
                  <div>assegnatario: {t.assegnatario ? t.assegnatario.nome : "non assegnato"}</div>
                  <div>
                    scadenza: {new Date(t.scadenza).toLocaleString()} {inRitardo(t) ? "⚠ in ritardo" : ""}
                  </div>

                  {t.stato === "aperto" && (
                    <button onClick={() => cambiaStato(t._id, "in carico")}>Prendi in carico</button>
                  )}
                  {t.stato === "in carico" && sonoAssegnatario(t) && (
                    <button onClick={() => cambiaStato(t._id, "in lavorazione")}>Avvia lavorazione</button>
                  )}
                  {t.stato === "in lavorazione" && sonoAssegnatario(t) && (
                    <button onClick={() => cambiaStato(t._id, "risolto")}>Risolvi</button>
                  )}

                  <button onClick={() => onApriTicket(t._id)}>Dettaglio</button>
                </div>
              ))}
          </div>
        ))}
      </div>
    </div>
  );
}

export default BoardOperatore;