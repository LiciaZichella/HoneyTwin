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
        localStorage.removeItem("token");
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
    return <p className="contenitore">Caricamento...</p>;
  }

  if (vista === "landing") {
    return (
      <div className="landing">
        <h1>TicketFlow</h1>
        <p>Gestione dei ticket di assistenza</p>
        <button onClick={() => setVista("auth")}>Accedi / Registrati</button>
      </div>
    );
  }

  if (vista === "auth") {
    return <Auth onLogin={handleLogin} />;
  }

  return (
    <div>
      <div className="barra">
        <span className="marchio">TicketFlow</span>
        <div className="utente-info">
          <span>{utente.nome} · {utente.ruolo}</span>
          {utente.ruolo === "admin" && vista !== "admin" && (
            <button className="bottone-secondario" onClick={() => setVista("admin")}>
              Pannello Admin
            </button>
          )}
          <button className="bottone-secondario" onClick={handleLogout}>Esci</button>
        </div>
      </div>

      <div className="contenitore">
        {vista === "dashboard" && (
          <div>
            {utente.ruolo === "cliente" && (
              <DashboardCliente onApriTicket={handleApriTicket} />
            )}
            {(utente.ruolo === "operatore" || utente.ruolo === "admin") && (
              <BoardOperatore onApriTicket={handleApriTicket} utente={utente} />
            )}
          </div>
        )}

        {vista === "dettaglio" && (
          <DettaglioTicket
            ticketId={ticketSelezionato}
            utente={utente}
            onIndietro={() => setVista("dashboard")}
          />
        )}

        {vista === "admin" && utente.ruolo === "admin" && (
          <div>
            <button className="bottone-secondario" onClick={() => setVista("dashboard")}>← Torna</button>
            <AdminPanel utente={utente} />
          </div>
        )}
      </div>
    </div>
  );
}

export default App;