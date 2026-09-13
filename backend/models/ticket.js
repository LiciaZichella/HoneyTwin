const mongoose = require('mongoose');

const ticketSchema = new mongoose.Schema({
  area: {
    type: String,
    required: true,
    enum: ['scheda prodotto', 'catalogo', 'ordini', 'reportistica', 'accesso e utenti', 'altro']
  },
  prodotto: {
    type: String,
    required: true
  },
  descrizione: {
    type: String,
    required: true
  },
  dettagli: {
    type: [String],
    default: []
  },
  criteriAccettazione: { //per essere valida una richiesta si dichiara come verrà verificato dall'utente che è stata risolta 
    type: [String],
    required: true
  },
  prioritaCliente: {
    type: String,
    required: true,
    enum: ['bassa', 'media', 'alta', 'urgente']
  },
  prioritaInterna: {
    type: String,
    enum: ['bassa', 'media', 'alta', 'urgente']
  },
  stato: {
    type: String,
    enum: ['aperto', 'in carico', 'in lavorazione', 'risolto', 'chiuso'], // 5 stati del ciclo di vita
    default: 'aperto'
  },
  riaperture: {
    type: Number,
    default: 0
  },
  motivoRiapertura: {
    type: String
  },
  richiestaRiapertura: {
    type: Boolean,
    default: false
  },
  chiusoIl: { //scritto dal server quando ticket viene chiuso, serve per il calcolo delle 72h
    type: Date
  },
  slaOre: { 
    type: Number
  },
  scadenza: { 
    type: Date 
  },
  autore: { 
    type: mongoose.Schema.Types.ObjectId, 
    ref: "User", 
    required: true 
  },
  assegnatario: { 
    type: mongoose.Schema.Types.ObjectId, 
    ref: "User" 
  },
}, {
  timestamps: true //aggiunge createdAt e updatedAt 
});

const Ticket = mongoose.model('Ticket', ticketSchema);

module.exports = Ticket;