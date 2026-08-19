const API = import.meta.env.VITE_API_URL || "http://localhost:3000";

export function apiFetch(percorso, opzioni = {}) {
  const token = localStorage.getItem("token");

  const headers = { "Content-Type": "application/json" };
  if (token) {
    headers.Authorization = "Bearer " + token;
  }

  return fetch(API + percorso, {
    method: opzioni.method || "GET",
    headers: headers,
    body: opzioni.body ? JSON.stringify(opzioni.body) : undefined,
  }).then((res) => {
    return res.json().then((dati) => {
      if (!res.ok) {
        throw new Error(dati.error || "Errore");
      }
      return dati;
    });
  });
}