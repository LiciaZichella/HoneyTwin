import { useState, useEffect } from "react";
import { apiFetch } from "./api";
import Auth from "./components/Auth";
import DashboardCliente from "./components/DashboardCliente";
import BoardOperatore from "./components/BoardOperatore";
import AdminPanel from "./components/AdminPanel";
import DettaglioTicket from "./components/DettaglioTicket";

function App() {
  const [utente, setUtente] = useState(null);
  const [vista, setVista] = useState("landing");
  const [caricamento, setCaricamento] = useState(true);
  const [ticketSelezionato, setTicketSelezionato] = useState(null);

  // all'avvio: se c'è un token, provo a ripristinare la sessione con /me
  useEffect(() => {
    const token = localStorage.getItem("token");
    if (!token) {
      setCaricamento(false);
      return;
    }
    apiFetch("/api/auth/me")
      .then((u) => {
        setUtente(u);
        setVista("dashboard");
        setCaricamento(false);
      })
      .catch(() => {
        localStorage.removeItem("token"); // token scaduto o non valido
        setCaricamento(false);
      });
  }, []);

  function handleLogin(u) {
    setUtente(u);
    setVista("dashboard");
  }

  function handleLogout() {
    localStorage.removeItem("token");
    setUtente(null);
    setVista("landing");
  }

  function handleApriTicket(id) {
    setTicketSelezionato(id);
    setVista("dettaglio");
  }

  if (caricamento) {
    return <p>Caricamento...</p>;
  }

  return (
    <div>
      {vista === "landing" && (
        <div>
          <h1>TicketFlow</h1>
          <button onClick={() => setVista("auth")}>Accedi / Registrati</button>
        </div>
      )}
      {vista === "auth" && <Auth onLogin={handleLogin} />}
      {vista === "dashboard" && utente && (
        <div>
          <p>Benvenuto {utente.nome} — ruolo: {utente.ruolo}</p>
          <button onClick={handleLogout}>Esci</button>

          {utente.ruolo === "admin" && (
            <button onClick={() => setVista("admin")}>Pannello Admin</button>
          )}

          {utente.ruolo === "cliente" && (
            <DashboardCliente onApriTicket={handleApriTicket} />
          )}

          {(utente.ruolo === "operatore" || utente.ruolo === "admin") && (
            <BoardOperatore onApriTicket={handleApriTicket} utente={utente} />
          )}
        </div>
      )}

            {vista === "dettaglio" && utente && (
        <DettaglioTicket
          ticketId={ticketSelezionato}
          utente={utente}
          onIndietro={() => setVista("dashboard")}
        />
      )}

      {vista === "admin" && utente && utente.ruolo === "admin" && (
        <div>
          <button onClick={() => setVista("dashboard")}>← Torna</button>
          <AdminPanel utente={utente} />
        </div>
      )}
    </div>
  );
}

export default App;