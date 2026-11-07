import { useState } from "react";
import { apiFetch } from "../api";

function Auth({ onLogin }) {
  const [modo, setModo] = useState("login"); // "login" oppure "registrazione"
  const [nome, setNome] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [azienda, setAzienda] = useState("");
  const [errore, setErrore] = useState("");
  const [inCorso, setInCorso] = useState(false);

  function inviaLogin() {
    setErrore("");
    if (!email.includes("@")) {
      setErrore("Inserisci un indirizzo email valido");
      return;
    }
    setInCorso(true);
    apiFetch("/api/auth/login", {
      method: "POST",
      body: { email: email, password: password },
    })
      .then((dati) => {
        localStorage.setItem("token", dati.token);
        onLogin(dati.utente);
      })
      .catch((err) => {
        setErrore(err.message);
        setInCorso(false);
      });
  }

  function inviaRegistrazione() {
    setErrore("");
    if (nome.trim() === "") {
      setErrore("Il nome è obbligatorio");
      return;
    }
    if (!email.includes("@")) {
      setErrore("Inserisci un indirizzo email valido");
      return;
    }
    if (password.length < 6) {
      setErrore("La password deve avere almeno 6 caratteri");
      return;
    }
    setInCorso(true);
    apiFetch("/api/auth/register", {
      method: "POST",
      body: { nome: nome, email: email, password: password, azienda: azienda },
    })
      .then(() => {
        return apiFetch("/api/auth/login", {
          method: "POST",
          body: { email: email, password: password },
        });
      })
      .then((dati) => {
        localStorage.setItem("token", dati.token);
        onLogin(dati.utente); //la rotta di registrazione non restituisce il token, concateno login
      }) //onLogin è la prop ricevuta da App per la vista
      .catch((err) => {
        setErrore(err.message);
        setInCorso(false);
      }); //unico catch dopo registrazione e login concatenate
  }

  function suInvio(e) {
    if (e.key === "Enter") {
      if (modo === "login") {
        inviaLogin();
      } else {
        inviaRegistrazione();
      }
    }
  }

    return (
    <div className="auth-schermo">
      <div className="auth-card card">
        <h2>{modo === "login" ? "Accedi" : "Registrati"}</h2>

        {modo === "registrazione" && (
          <input placeholder="Nome" value={nome} onChange={(e) => setNome(e.target.value)} />
        )}

        <input
          type="email"
          placeholder="Email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          onKeyDown={suInvio}
        />
        <input
          type="password"
          placeholder="Password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          onKeyDown={suInvio} /* intercetta l'invio da tastiera */
        />
        {modo === "registrazione" && password.length > 0 && password.length < 6 && (
          <p className="suggerimento">Almeno 6 caratteri ({password.length}/6)</p>
        )}

        {modo === "registrazione" && (
          <input
            placeholder="Azienda (opzionale)"
            value={azienda}
            onChange={(e) => setAzienda(e.target.value)}
          />
        )}

        {modo === "login" ? (
          <button onClick={inviaLogin} disabled={inCorso}>
            {inCorso ? "Accesso in corso..." : "Accedi"}
          </button>
        ) : (
          <button onClick={inviaRegistrazione} disabled={inCorso}>
            {inCorso ? "Registrazione in corso..." : "Registrati"}
          </button>
        )}

        {errore && <p className="errore">{errore}</p>}

        <p className="auth-toggle">
          {modo === "login" ? "Non hai un account?" : "Hai già un account?"}
          <button onClick={() => setModo(modo === "login" ? "registrazione" : "login")}>
            {modo === "login" ? "Registrati" : "Accedi"}
          </button>
        </p>
      </div>
    </div>
  );
}

export default Auth;