require('dotenv').config();
const express = require('express');
const mongoose = require('mongoose');
const ticketRoutes = require("./routes/tickets");
const swaggerUi = require("swagger-ui-express");
const swaggerDocument = require("./swagger");

const http = require("http");
const { Server } = require("socket.io");

const app = express();
const port = process.env.PORT || 3000;

const server = http.createServer(app);

const io = new Server(server, {
  cors: { origin: process.env.FRONTEND_URL || "http://localhost:5173" },
});

io.on("connection", (socket) => {
  console.log("Client connesso:", socket.id);
  socket.on("disconnect", () => {
    console.log("Client disconnesso:", socket.id);
  });
});

// rendo io disponibile alle rotte
app.set("io", io);

mongoose.connect(process.env.MONGO_URI);

const db = mongoose.connection;
db.once('open', () => {
  console.log('Connesso a MongoDB Atlas');
});
db.on('error', (err) => {
  console.error('Errore di connessione a MongoDB:', err);
});

app.use((req, res, next) => {
    res.setHeader('Access-Control-Allow-Origin', process.env.FRONTEND_URL || 'http://localhost:5173');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, PATCH, DELETE');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type, Authorization');
  if (req.method === 'OPTIONS') {
    return res.status(200).end();
  }
  next();
});

app.use(express.json());

app.use("/api-docs", swaggerUi.serve, swaggerUi.setup(swaggerDocument));

const authRoutes = require("./routes/auth");
app.use("/api/auth", authRoutes);

const statsRoutes = require("./routes/stats");
app.use("/api/stats", statsRoutes);

const usersRoutes = require("./routes/users");
app.use("/api/users", usersRoutes);

app.use("/api/tickets", ticketRoutes);

server.listen(port, () => {
  console.log(`Server in ascolto sulla porta ${port}`);
});