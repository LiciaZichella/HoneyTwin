import { useState, useEffect } from "react";
import { Routes, Route, Navigate, NavLink, Outlet, useNavigate, useLocation, useParams, Link } from "react-router-dom";
import { apiFetch, EVENTO_SESSIONE_SCADUTA } from "./api";
import Landing from "./components/Landing";
import Auth from "./components/Auth";
import DashboardCliente from "./components/DashboardCliente";
import BoardOperatore from "./components/BoardOperatore";
import AdminPanel from "./components/AdminPanel";
import DettaglioTicket from "./components/DettaglioTicket";
import socket from "./socket";

// Percorsi dell'applicazione (ogni vista ha il suo indirizzo, quindi funzionano
// i pulsanti avanti/indietro del browser, il ricaricamento e i link diretti):
//   /             pagina iniziale
//   /accedi       login e registrazione
//   /ticket       dashboard del cliente oppure board dell'operatore
//   /ticket/:id   dettaglio di un ticket
//   /admin        pannello di amministrazione (solo admin)

function App() {
  const [utente, setUtente] = useState(null);
  const [caricamento, setCaricamento] = useState(true);
  const [notifiche, setNotifiche] = useState([]);
  const navigate = useNavigate();

  useEffect(() => { //per il ripristino della sessione
    const token = localStorage.getItem("token");
    if (!token) {
      setCaricamento(false);
      return;
    }
    apiFetch("/api/auth/me")
      .then((u) => {
        setUtente(u);
        setCaricamento(false);
      })
      .catch(() => {
        localStorage.removeItem("token");
        setCaricamento(false);
      });
  }, []);

  // se il token scade durante l'uso, api.js lancia questo evento: torno al login
  useEffect(() => {
    function suSessioneScaduta() {
      setUtente(null);
      navigate("/accedi", { replace: true });
    }
    window.addEventListener(EVENTO_SESSIONE_SCADUTA, suSessioneScaduta);
    return () => window.removeEventListener(EVENTO_SESSIONE_SCADUTA, suSessioneScaduta);
  }, [navigate]);

  // la connessione in tempo reale parte solo da autenticati, con il token:
  // il server mette ogni utente nelle sue "stanze" e gli manda solo i suoi eventi
  useEffect(() => {
    if (!utente) {
      socket.disconnect();
      return;
    }
    socket.connect();
    return () => socket.disconnect();
  }, [utente]);

  useEffect(() => {
    function suNotifica(dato) {
      if (!utente) return;
      const id = Date.now() + Math.random(); // evita id duplicati se arrivano due notifiche insieme
      setNotifiche((precedenti) => [...precedenti, { id: id, testo: dato.testo }]);

      setTimeout(() => {
        setNotifiche((precedenti) => precedenti.filter((n) => n.id !== id));
      }, 5000);
    }

    socket.on("notifica", suNotifica);
    return () => {
      socket.off("notifica", suNotifica);
    };
  }, [utente]);

  function handleLogin(u) {
    setUtente(u);
  }
  function handleLogout() {
    localStorage.removeItem("token");
    setUtente(null);
  }

  if (caricamento) {
    return <p className="contenitore">Caricamento...</p>;
  }

  return (
    <Routes>
      <Route path="/" element={utente ? <Navigate to="/ticket" replace /> : <Landing />} />
      <Route path="/accedi" element={<PaginaAccesso utente={utente} onLogin={handleLogin} />} />
      <Route path="/esci" element={<Esci utente={utente} onLogout={handleLogout} />} />

      <Route element={<RichiedeAccesso utente={utente} />}>
        <Route
          element={
            <Layout
              utente={utente}
              notifiche={notifiche}
              setNotifiche={setNotifiche}
            />
          }
        >
          <Route path="/ticket" element={<Dashboard utente={utente} />} />
          <Route path="/ticket/:id" element={<PaginaDettaglio utente={utente} />} />
          <Route
            path="/admin"
            element={
              utente && utente.ruolo === "admin" ? (
                <div>
                  <Link to="/ticket" className="bottone-secondario link-bottone">← Torna</Link>
                  <AdminPanel utente={utente} />
                </div>
              ) : (
                <Navigate to="/ticket" replace />
              )
            }
          />
        </Route>
      </Route>

      <Route path="*" element={<NonTrovata />} />
    </Routes>
  );
}

// dopo il login torna alla pagina che l'utente voleva aprire (per esempio un link a un ticket)
function PaginaAccesso({ utente, onLogin }) {
  const location = useLocation();
  const destinazione = (location.state && location.state.da) || "/ticket";
  if (utente) {
    return <Navigate to={destinazione} replace />;
  }
  return <Auth onLogin={onLogin} />;
}

// pagina di uscita: chiude la sessione e torna alla pagina iniziale.
// È una pagina a sé, fuori da quelle protette, così il logout non passa da /accedi
function Esci({ utente, onLogout }) {
  useEffect(() => {
    if (utente) onLogout();
  }, [utente, onLogout]);
  // aspetto che l'utente sia davvero uscito, altrimenti "/" rimanderebbe alla board
  return utente ? null : <Navigate to="/" replace />;
}

// protegge le pagine riservate: senza login si va su /accedi, ricordando dove si voleva andare
function RichiedeAccesso({ utente }) {
  const location = useLocation();
  if (!utente) {
    return <Navigate to="/accedi" replace state={{ da: location.pathname }} />;
  }
  return <Outlet />;
}

function Layout({ utente, notifiche, setNotifiche }) {
  return (
    <div>
      <div className="barra">
        <Link to="/ticket" className="marchio">TicketFlow</Link>
        <div className="utente-info">
          <span>{utente.nome} · {utente.ruolo}</span>
          {utente.ruolo === "admin" && (
            <NavLink to="/admin" className="bottone-secondario link-bottone">
              Pannello Admin
            </NavLink>
          )}
          <Link to="/esci" replace className="bottone-secondario link-bottone">Esci</Link>
        </div>
      </div>

      <div className="notifiche">
        {notifiche.map((n) => (
          <div className="notifica" key={n.id}>
            {n.testo}
            <button onClick={() => setNotifiche((attuali) => attuali.filter((x) => x.id !== n.id))}>×</button>
          </div>
        ))}
      </div>

      <div className="contenitore">
        <Outlet />
      </div>
    </div>
  );
}

function Dashboard({ utente }) {
  const navigate = useNavigate();
  const apriTicket = (id) => navigate(`/ticket/${id}`);

  if (utente.ruolo === "cliente") {
    return <DashboardCliente onApriTicket={apriTicket} />;
  }
  return <BoardOperatore onApriTicket={apriTicket} utente={utente} />;
}

function PaginaDettaglio({ utente }) {
  const { id } = useParams();
  const navigate = useNavigate();
  return (
    <DettaglioTicket
      key={id}
      ticketId={id}
      utente={utente}
      onIndietro={() => navigate("/ticket")}
    />
  );
}

function NonTrovata() {
  return (
    <div className="contenitore">
      <h2>Pagina non trovata</h2>
      <p className="stato-riga">L'indirizzo non corrisponde a nessuna pagina di TicketFlow.</p>
      <Link to="/">Torna alla pagina iniziale</Link>
    </div>
  );
}

export default App;
