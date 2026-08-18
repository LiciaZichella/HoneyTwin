function inviaWebhook(ticket) {
  const url = process.env.WEBHOOK_URL;
  if (!url) {
    return; // se non è configurato, non faccio nulla
  }

  const messaggio = {
    content: `🚨 Nuovo ticket URGENTE\n**${ticket.descrizione}**\nArea: ${ticket.area} — Prodotto: ${ticket.prodotto}\nScadenza SLA: ${new Date(ticket.scadenza).toLocaleString("it-IT")}`,
  };

  fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(messaggio),
  })
    .then(() => console.log("Webhook inviato"))
    .catch((err) => console.error("Errore invio webhook:", err.message));
}

module.exports = inviaWebhook;