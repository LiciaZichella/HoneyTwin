require('dotenv').config();
const express = require('express');
const mongoose = require('mongoose');
const Ticket = require('./models/ticket');

const app = express();
const port = 3000;

mongoose.connect(process.env.MONGO_URI);

const db = mongoose.connection;
db.once('open', () => {
  console.log('Connesso a MongoDB Atlas');
});
db.on('error', (err) => {
  console.error('Errore di connessione a MongoDB:', err);
});

app.use((req, res, next) => {
  res.setHeader('Access-Control-Allow-Origin', 'http://localhost:5173');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, PATCH, DELETE');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');
  if (req.method === 'OPTIONS') {
    return res.status(200).end();
  }
  next();
});

app.use(express.json());

app.get('/api/tickets', (req, res) => {
  Ticket.find()
    .then((tickets) => res.json(tickets))
    .catch((err) => res.status(500).json({ error: 'Errore nel recupero dei ticket' }));
});

app.post('/api/tickets', (req, res) => {
  const nuovoTicket = new Ticket({
    area: req.body.area,
    prodotto: req.body.prodotto,
    descrizione: req.body.descrizione,
    dettagli: req.body.dettagli,
    criteriAccettazione: req.body.criteriAccettazione,
    prioritaCliente: req.body.prioritaCliente
  });

  nuovoTicket.save()
    .then((ticketSalvato) => res.status(201).json(ticketSalvato))
    .catch((err) => res.status(400).json({ error: err.message }));
});

app.listen(port, () => {
  console.log(`Server in ascolto sulla porta ${port}`);
});