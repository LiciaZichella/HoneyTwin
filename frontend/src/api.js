const API = import.meta.env.VITE_API_URL || "http://localhost:3000";

// evento lanciato quando il server risponde 401 a un utente che era loggato
export const EVENTO_SESSIONE_SCADUTA = "ticketflow:sessione-scaduta";

export function apiFetch(percorso, opzioni = {}) {
  const token = localStorage.getItem("token"); //token riletto a ogni chiamata, localStorage per mantenersi loggati

  const headers = { "Content-Type": "application/json" };
  if (token) {
    headers.Authorization = "Bearer " + token;
  }

  return fetch(API + percorso, {
    method: opzioni.method || "GET",
    headers: headers,
    body: opzioni.body ? JSON.stringify(opzioni.body) : undefined,
  })
    .catch(() => {
      // il server non risponde (spento, o in riattivazione sul piano gratuito)
      throw new Error("Server non raggiungibile, riprova tra qualche secondo");
    })
    .then((res) => {
      // non tutte le risposte hanno un corpo JSON (per esempio un errore HTML del proxy)
      return res.text().then((testo) => {
        let dati = {};
        try {
          dati = testo ? JSON.parse(testo) : {};
        } catch {
          dati = { error: testo };
        }
        if (res.status === 401 && token) {
          // token scaduto o non più valido: chiudo la sessione
          localStorage.removeItem("token");
          window.dispatchEvent(new Event(EVENTO_SESSIONE_SCADUTA));
        }
        if (!res.ok) {
          throw new Error(dati.error || "Errore");
        }
        return dati;
      });
    });
}
