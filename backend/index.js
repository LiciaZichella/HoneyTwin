require('dotenv').config(); //carica l'env e rende disponibili le variabili con process.env
const express = require('express');
const mongoose = require('mongoose');
const ticketRoutes = require("./routes/tickets");
const swaggerUi = require("swagger-ui-express");
const swaggerDocument = require("./swagger");

const http = require("http");
const { Server } = require("socket.io");
const { configuraSocket } = require("./realtime");

const app = express();
const port = process.env.PORT || 3000;

const server = http.createServer(app); //socket.IO deve agganciarsi alllo stesso server HTTP in cui gira Express

const io = new Server(server, {
  cors: { origin: process.env.FRONTEND_URL || "http://localhost:5173" },
});

configuraSocket(io); // autenticazione JWT e stanze: ogni client riceve solo gli eventi che lo riguardano

// rendo io disponibile alle rotte
app.set("io", io);

mongoose.connect(process.env.MONGO_URI);

const db = mongoose.connection;
db.once('open', () => { //once unica volta  
  console.log('Connesso a MongoDB Atlas');
});
db.on('error', (err) => { //on in ascolto sempre
  console.error('Errore di connessione a MongoDB:', err);
});

app.use((req, res, next) => {
    res.setHeader('Access-Control-Allow-Origin', process.env.FRONTEND_URL || 'http://localhost:5173'); // chi può chiamare
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, PATCH, DELETE'); //quali verbi HTTP accettato
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type, Authorization'); //quali header il client puo inviare
  if (req.method === 'OPTIONS') {
    return res.status(200).end();
  }
  next();
});

app.use(express.json()); //per poi usare req.body

// controllo di salute, usato da Docker per sapere quando il servizio è pronto
app.get("/api/health", (req, res) => {
  res.json({ ok: true, istanza: process.env.ISTANZA || "reale", db: mongoose.connection.readyState === 1 });
});

app.use("/api-docs", swaggerUi.serve, swaggerUi.setup(swaggerDocument));

const authRoutes = require("./routes/auth");
app.use("/api/auth", authRoutes); //ogni router montato su un prefisso

const statsRoutes = require("./routes/stats");
app.use("/api/stats", statsRoutes);

const usersRoutes = require("./routes/users");
app.use("/api/users", usersRoutes);

app.use("/api/tickets", ticketRoutes);

server.listen(port, () => {
  console.log(`Server in ascolto sulla porta ${port}`);
});