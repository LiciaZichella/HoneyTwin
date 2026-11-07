import { useState, useEffect } from "react";
import { apiFetch } from "../api";

const RUOLI = ["cliente", "operatore", "admin"];

function AdminPanel({ utente }) {
  const [utenti, setUtenti] = useState([]);
  const [stats, setStats] = useState(null);
  const [tickets, setTickets] = useState([]);
  const [errore, setErrore] = useState("");

  function caricaUtenti() {
    apiFetch("/api/users")
      .then((dati) => setUtenti(dati))
      .catch((err) => setErrore(err.message));
  }

  function caricaTickets() {
    apiFetch("/api/tickets")
      .then((dati) => setTickets(dati))
      .catch((err) => setErrore(err.message));
  }

  function caricaStats() {
    apiFetch("/api/stats")
      .then((dati) => setStats(dati))
      .catch((err) => setErrore(err.message));
  }

  useEffect(() => {
    caricaUtenti();
    caricaStats();
    caricaTickets();
  }, []);

  function cambiaRuolo(id, nuovoRuolo) {
    apiFetch(`/api/users/${id}/ruolo`, {
      method: "PATCH",
      body: { ruolo: nuovoRuolo },
    })
      .then(() => caricaUtenti())
      .catch((err) => setErrore(err.message));
  }

  function eliminaUtente(id) {
    const conferma = window.confirm("Vuoi davvero eliminare questo utente?");
    if (!conferma) {
      return;
    }
    apiFetch(`/api/users/${id}`, { method: "DELETE" })
      .then(() => caricaUtenti())
      .catch((err) => setErrore(err.message));
  }

  function eliminaTicket(id) {
    const conferma = window.confirm("Vuoi davvero eliminare questo ticket?");
    if (!conferma) {
      return;
    }
    apiFetch(`/api/tickets/${id}`, { method: "DELETE" })
      .then(() => {
        caricaTickets();
        caricaStats();
      })
      .catch((err) => setErrore(err.message));
  }

  function classeStato(stato) {
    return stato.replace(/ /g, "-");
  }

  return (
    <div>
      <h2>Pannello Admin</h2>
      {errore && <p className="errore">{errore}</p>}

      <div className="admin-sezione">
        <div className="sezione-titolo">Statistiche</div>
        {stats && (
          <div>
            <div className="metriche">
              <div className="metrica">
                <div className="numero">{stats.totale}</div>
                <div className="etichetta">Ticket totali</div>
              </div>
              <div className="metrica rossa">
                <div className="numero">{stats.inRitardo}</div>
                <div className="etichetta">In ritardo</div>
              </div>
              <div className="metrica ambra">
                <div className="numero">{stats.tempoMedioRisoluzioneOre.toFixed(1)}</div>
                <div className="etichetta">Ore medie di risoluzione</div>
              </div>
            </div>

            <div className="stato-riga">Distribuzione per stato</div>
            <div className="distribuzione">
              {Object.keys(stats.perStato).map((s) => (
                <span className={"pillola s-" + classeStato(s)} key={s}>{s}: {stats.perStato[s]}</span>
              ))}
            </div>

            <div className="stato-riga" style={{ marginTop: "10px" }}>Distribuzione per priorità</div>
            <div className="distribuzione">
              {Object.keys(stats.perPriorita).map((p) => (
                <span className={"pillola p-" + p} key={p}>{p}: {stats.perPriorita[p]}</span>
              ))}
            </div>
          </div>
        )}
      </div>

      <div className="admin-sezione">
        <div className="sezione-titolo">Gestione utenti</div>
        <table className="tabella">
          <thead>
            <tr>
              <th>Nome</th>
              <th>Email</th>
              <th>Azienda</th>
              <th>Ruolo</th>
              <th>Registrato</th>
              <th>Azioni</th>
            </tr>
          </thead>
          <tbody>
            {utenti.map((u) => (
              <tr key={u._id}>
                <td>{u.nome}</td>
                <td>{u.email}</td>
                <td>{u.azienda || "—"}</td>
                <td><span className={"pillola r-" + u.ruolo}>{u.ruolo}</span></td>
                <td>{new Date(u.createdAt).toLocaleDateString("it-IT")}</td>
                <td>
                  <div className="riga-azioni">
                    <select
                      value={u.ruolo}
                      onChange={(e) => cambiaRuolo(u._id, e.target.value)}
                      disabled={u._id === utente._id}
                    >
                      {RUOLI.map((r) => <option key={r} value={r}>{r}</option>)}
                    </select>
                    <button
                      className="bottone-pericolo"
                      onClick={() => eliminaUtente(u._id)}
                      disabled={u._id === utente._id}
                    >
                      Elimina
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="admin-sezione">
        <div className="sezione-titolo">Tutti i ticket</div>
        <table className="tabella">
          <thead>
            <tr>
              <th>Descrizione</th>
              <th>Area</th>
              <th>Priorità</th>
              <th>Stato</th>
              <th>Creato</th>
              <th>Azioni</th>
            </tr>
          </thead>
          <tbody>
            {tickets.map((t) => (
              <tr key={t._id}>
                <td>{t.descrizione}</td>
                <td>{t.area}</td>
                <td><span className={"pillola p-" + t.prioritaCliente}>{t.prioritaCliente}</span></td>
                <td><span className={"pillola s-" + classeStato(t.stato)}>{t.stato}</span></td>
                <td>{new Date(t.createdAt).toLocaleDateString("it-IT")}</td>
                <td>
                  <button className="bottone-pericolo" onClick={() => eliminaTicket(t._id)}>
                    Elimina
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {tickets.length === 0 && <p className="stato-riga">Nessun ticket nel sistema.</p>}
      </div>
    </div>
  );
}

export default AdminPanel;