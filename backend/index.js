const express = require('express'); //importare express, commonjs 

const app = express(); //creare un'applicazione express

const port = 3000;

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