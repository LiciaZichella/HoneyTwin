import { useState } from "react";
import { apiFetch } from "../api";

function Auth({ onLogin }) {
  const [modo, setModo] = useState("login"); // "login" oppure "registrazione"
  const [nome, setNome] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [azienda, setAzienda] = useState("");
  const [errore, setErrore] = useState("");

  function inviaLogin() {
    setErrore("");
    apiFetch("/api/auth/login", {
      method: "POST",
      body: { email: email, password: password },
    })
      .then((dati) => {
        localStorage.setItem("token", dati.token);
        onLogin(dati.utente);
      })
      .catch((err) => setErrore(err.message));
  }

  function inviaRegistrazione() {
    setErrore("");
    apiFetch("/api/auth/register", {
      method: "POST",
      body: { nome: nome, email: email, password: password, azienda: azienda },
    })
      .then(() => {
        // dopo la registrazione faccio subito il login
        return apiFetch("/api/auth/login", {
          method: "POST",
          body: { email: email, password: password },
        });
      })
      .then((dati) => {
        localStorage.setItem("token", dati.token);
        onLogin(dati.utente);
      })
      .catch((err) => setErrore(err.message));
  }

    return (
    <div className="auth-schermo">
      <div className="auth-card card">
        <h2>{modo === "login" ? "Accedi" : "Registrati"}</h2>

        {modo === "registrazione" && (
          <input placeholder="Nome" value={nome} onChange={(e) => setNome(e.target.value)} />
        )}

        <input placeholder="Email" value={email} onChange={(e) => setEmail(e.target.value)} />
        <input
          type="password"
          placeholder="Password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />

        {modo === "registrazione" && (
          <input
            placeholder="Azienda (opzionale)"
            value={azienda}
            onChange={(e) => setAzienda(e.target.value)}
          />
        )}

        {modo === "login" ? (
          <button onClick={inviaLogin}>Accedi</button>
        ) : (
          <button onClick={inviaRegistrazione}>Registrati</button>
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