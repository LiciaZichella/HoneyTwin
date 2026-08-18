import { useState, useEffect } from "react";
import { apiFetch } from "../api";

const RUOLI = ["cliente", "operatore", "admin"];

function AdminPanel({ utente }) {
  const [utenti, setUtenti] = useState([]);
  const [stats, setStats] = useState(null);

  function caricaUtenti() {
    apiFetch("/api/users")
      .then((dati) => setUtenti(dati))
      .catch((err) => console.error(err));
  }

  function caricaStats() {
    apiFetch("/api/stats")
      .then((dati) => setStats(dati))
      .catch((err) => console.error(err));
  }

  useEffect(() => {
    caricaUtenti();
    caricaStats();
  }, []);

  function cambiaRuolo(id, nuovoRuolo) {
    apiFetch(`/api/users/${id}/ruolo`, {
      method: "PATCH",
      body: { ruolo: nuovoRuolo },
    })
      .then(() => caricaUtenti())
      .catch((err) => console.error(err));
  }

  function eliminaUtente(id) {
    const conferma = window.confirm("Vuoi davvero eliminare questo utente?");
    if (!conferma) {
      return;
    }
    apiFetch(`/api/users/${id}`, { method: "DELETE" })
      .then(() => caricaUtenti())
      .catch((err) => console.error(err));
  }

  return (
    <div>
      <h2>Pannello Admin</h2>

      <h3>Statistiche</h3>
      {stats && (
        <div>
          <div>Ticket totali: {stats.totale}</div>
          <div>In ritardo: {stats.inRitardo}</div>
          <div>Tempo medio di risoluzione: {stats.tempoMedioRisoluzioneOre.toFixed(1)} ore</div>
          <div>
            Per stato:{" "}
            {Object.keys(stats.perStato).map((s) => `${s}: ${stats.perStato[s]}`).join(" · ")}
          </div>
          <div>
            Per priorità:{" "}
            {Object.keys(stats.perPriorita).map((p) => `${p}: ${stats.perPriorita[p]}`).join(" · ")}
          </div>
        </div>
      )}

      <h3>Gestione utenti</h3>
      <table>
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
              <td>
                <select
                  value={u.ruolo}
                  onChange={(e) => cambiaRuolo(u._id, e.target.value)}
                  disabled={u._id === utente._id}
                >
                  {RUOLI.map((r) => (
                    <option key={r} value={r}>{r}</option>
                  ))}
                </select>
              </td>
              <td>{new Date(u.createdAt).toLocaleDateString()}</td>
              <td>
                <button onClick={() => eliminaUtente(u._id)} disabled={u._id === utente._id}>
                  Elimina
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default AdminPanel;