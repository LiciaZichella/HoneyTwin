const express = require('express'); //importare express, commonjs 

const app = express(); //creare un'applicazione express

const port = 3000;

app.get('/', (req, res) => {
  res.json({ message: 'Il server Mini-SOC è attivo' });
});

app.listen(port, () => {
  console.log(`Server in ascolto sulla porta ${port}`);
});