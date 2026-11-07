import { io } from "socket.io-client";

// la connessione non parte da sola: App la apre dopo il login e la chiude al logout.
// Il token viene letto a ogni (ri)connessione, così il server sa chi è l'utente.
const socket = io(import.meta.env.VITE_API_URL || "http://localhost:3000", {
  autoConnect: false,
  auth: (cb) => cb({ token: localStorage.getItem("token") }),
});

export default socket;
