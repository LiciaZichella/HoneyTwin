const mongoose = require('mongoose');

const incidentSchema = new mongoose.Schema({
  titolo: {
    type: String,
    required: true
  },
  descrizione: {
    type: String,
    required: true
  },
  gravita: {
    type: String,
    enum: ['bassa', 'media', 'alta', 'critica'],
    default: 'media'
  },
  categoria: {
    type: String,
    required: true
  },
  stato: {
    type: String,
    enum: ['aperto', 'in lavorazione', 'risolto'],
    default: 'aperto'
  }
}, {
  timestamps: true
});

const Incident = mongoose.model('Incident', incidentSchema);

module.exports = Incident;