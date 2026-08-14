import { useState, useEffect } from "react";
import { apiFetch } from "./api";
import Auth from "./components/Auth";

function App() {
  const [utente, setUtente] = useState(null);
  const [vista, setVista] = useState("landing");
  const [caricamento, setCaricamento] = useState(true);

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
          {/* Blocco 2: qui andrà la dashboard cliente o la board operatore */}
        </div>
      )}
    </div>
  );
}

export default App;