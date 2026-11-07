import { useNavigate } from "react-router-dom";

// pagina iniziale pubblica, prima era la vista "landing" dentro App
function Landing() {
  const navigate = useNavigate();

  return (
    <div className="landing">
      <div className="hero">
        <div className="hero-testo">
          <span className="eyebrow">Assistenza senza ambiguità</span>
          <h1>Ogni ticket nasce <span>completo</span>.</h1>
          <p className="tagline">TicketFlow guida la segnalazione e gestisce da sé priorità, scadenze e ruoli.</p>
          <p className="sotto">Form strutturato con criteri di accettazione, SLA automatiche e board del team.</p>
          <div className="hero-azioni">
            <button onClick={() => navigate("/accedi")}>Accedi / Registrati</button>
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

export default Landing;
