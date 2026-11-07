function inviaWebhook(ticket) {
  const url = process.env.WEBHOOK_URL;
  if (!url) {
    return; // se non è configurato, non faccio nulla
  }

  const messaggio = { //content è quello che si aspetta l'API di Discord
    content: `🚨 Nuovo ticket URGENTE\n**${ticket.descrizione}**\nArea: ${ticket.area} — Prodotto: ${ticket.prodotto}\nScadenza SLA: ${new Date(ticket.scadenza).toLocaleString("it-IT")}`,
  };

  fetch(url, { //uso fetch nativo di Node.js
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(messaggio),
  })
    .then(() => console.log("Webhook inviato"))
    .catch((err) => console.error("Errore invio webhook:", err.message)); //l'errore viene catturato e si ferma nei log
} //il fallimento del webook non deve mai far fallire la creazione di un ticket (catch dentro inviaWebhook e no nella rotta)

module.exports = inviaWebhook;