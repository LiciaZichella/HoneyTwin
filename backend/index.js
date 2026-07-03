require('dotenv').config();
const express = require('express');
const mongoose = require('mongoose');
const Incident = require('./models/incident');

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

app.get('/', (req, res) => {
  res.json({ message: 'Il server Mini-SOC è attivo' });
});

app.get('/api/incidents', (req, res) => {
  Incident.find()
    .then((incidenti) => res.json(incidenti))
    .catch((err) => res.status(500).json({ error: 'Errore nel recupero degli incidenti' }));
});

app.post('/api/incidents', (req, res) => {
  const nuovoIncidente = new Incident({
    titolo: req.body.titolo,
    descrizione: req.body.descrizione,
    gravita: req.body.gravita,
    categoria: req.body.categoria
  });

  nuovoIncidente.save()
    .then((incidenteSalvato) => res.status(201).json(incidenteSalvato))
    .catch((err) => res.status(400).json({ error: err.message }));
});

app.listen(port, () => {
  console.log(`Server in ascolto sulla porta ${port}`);
});