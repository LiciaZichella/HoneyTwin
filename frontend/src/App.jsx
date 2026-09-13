import { useState, useEffect } from "react";
import { apiFetch } from "./api";
import Auth from "./components/Auth";
import DashboardCliente from "./components/DashboardCliente";
import BoardOperatore from "./components/BoardOperatore";
import AdminPanel from "./components/AdminPanel";
import DettaglioTicket from "./components/DettaglioTicket";
import socket from "./socket";

function App() {
  const [utente, setUtente] = useState(null);
  const [vista, setVista] = useState("landing");
  const [caricamento, setCaricamento] = useState(true);
  const [ticketSelezionato, setTicketSelezionato] = useState(null);
  const [notifiche, setNotifiche] = useState([]);

  useEffect(() => { //per il ripristino della sessione 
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

  useEffect(() => {
    function suNotifica(dato) {
      if (!utente) return;

      // mostro solo le notifiche che mi riguardano
      const perMioRuolo =
        dato.perRuolo === "operatore" &&
        (utente.ruolo === "operatore" || utente.ruolo === "admin");
      const perMe = dato.perUtente === utente._id;
      if (!perMioRuolo && !perMe) return;

      const id = Date.now();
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
        <div className="hero">
          <div className="hero-testo">
            <span className="eyebrow">Assistenza senza ambiguità</span>
            <h1>Ogni ticket nasce <span>completo</span>.</h1>
            <p className="tagline">TicketFlow guida la segnalazione e gestisce da sé priorità, scadenze e ruoli.</p>
            <p className="sotto">Form strutturato con criteri di accettazione, SLA automatiche e board del team.</p>
            <div className="hero-azioni">
              <button onClick={() => setVista("auth")}>Accedi / Registrati</button>
            </div>
          </div>

          <div className="hero-peek">
            <div className="peek-colonna">
              <div className="peek-header aperto">aperto · 2</div>
              <div className="peek-card bordo-aperto">
                <p>Checkout in errore</p>
                <span className="pillola p-urgente">urgente</span>
                <span className="pillola p-ritardo pulsante-ritardo">in ritardo</span>
              </div>
              <div className="peek-card bordo-aperto ritardo-b">
                <p>Report mensile vuoto</p>
                <span className="pillola p-media">media</span>
              </div>
            </div>

            <div className="peek-colonna sfalsata">
              <div className="peek-header lavorazione">in lavorazione · 1</div>
              <div className="peek-card bordo-lavorazione ritardo-c">
                <p>Filtro catalogo non funziona</p>
                <span className="pillola p-alta">alta</span>
                <p className="peek-meta">Giulia · scade tra 3h</p>
              </div>
            </div>
          </div>
        </div>

        <div className="passi">
          <div className="passo">
            <div className="passo-numero passo-1">1</div>
            <h3>Form guidato</h3>
            <p>Area, descrizione e criteri di accettazione obbligatori: niente segnalazioni vaghe.</p>
          </div>
          <div className="passo">
            <div className="passo-numero passo-2">2</div>
            <h3>SLA automatiche</h3>
            <p>La priorità fissa una scadenza calcolata dal server. È sempre chiaro cosa è in ritardo.</p>
          </div>
          <div className="passo">
            <div className="passo-numero passo-3">3</div>
            <h3>Ruoli e permessi</h3>
            <p>Cliente, operatore e admin: ognuno vede e fa solo ciò che gli compete.</p>
          </div>
        </div>

        <div className="ciclo">
          <h2>Un percorso chiaro, dall'apertura alla chiusura</h2>
          <p className="sotto">Ogni passaggio di stato è controllato: nessun salto, nessuna sorpresa.</p>

          <div className="catena">
            <div className="tappa">
              <span className="pillola s-aperto">aperto</span>
              <p>il cliente segnala</p>
            </div>
            <span className="freccia">→</span>
            <div className="tappa">
              <span className="pillola s-in-carico">in carico</span>
              <p>un operatore lo prende</p>
            </div>
            <span className="freccia">→</span>
            <div className="tappa">
              <span className="pillola s-in-lavorazione">in lavorazione</span>
              <p>si lavora alla soluzione</p>
            </div>
            <span className="freccia">→</span>
            <div className="tappa">
              <span className="pillola s-risolto">risolto</span>
              <p>il cliente verifica</p>
            </div>
            <span className="freccia">→</span>
            <div className="tappa">
              <span className="pillola s-chiuso">chiuso</span>
              <p>riapribile entro 72h</p>
            </div>
          </div>
        </div>

        <div className="piede">Politecnico di Bari · Fondamenti del Web</div>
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

      <div className="notifiche">
        {notifiche.map((n) => (
          <div className="notifica" key={n.id}>
            {n.testo}
            <button onClick={() => setNotifiche(notifiche.filter((x) => x.id !== n.id))}>×</button>
          </div>
        ))}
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