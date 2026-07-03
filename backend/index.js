require('dotenv').config();
const express = require('express');
const mongoose = require('mongoose');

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
  next();
});

app.get('/', (req, res) => {
  res.json({ message: 'Il server Mini-SOC è attivo' });
});

app.listen(port, () => {
  console.log(`Server in ascolto sulla porta ${port}`);
});