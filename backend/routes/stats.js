const express = require("express");
const router = express.Router();
const Ticket = require("../models/ticket");
const autentica = require("../middleware/autentica");
const authorize = require("../middleware/authorize");

router.get("/", autentica, authorize(2), (req, res) => {
  Ticket.find()
    .then((tickets) => {
      const perStato = {};
      const perPriorita = {};
      let inRitardo = 0;
      let sommaOre = 0;
      let risolti = 0;
      const adesso = Date.now();

      tickets.forEach((t) => {
        perStato[t.stato] = (perStato[t.stato] || 0) + 1;
        perPriorita[t.prioritaCliente] = (perPriorita[t.prioritaCliente] || 0) + 1;

        const scaduto = t.scadenza && t.scadenza.getTime() < adesso; //calcolato se 'in ritardo'
        const nonConcluso = t.stato !== "risolto" && t.stato !== "chiuso";
        if (scaduto && nonConcluso) {
          inRitardo = inRitardo + 1;
        }

        if (t.chiusoIl) {
          const ore = (t.chiusoIl.getTime() - t.createdAt.getTime()) / (1000 * 60 * 60);
          // ignoro valori incoerenti (chiusura precedente alla creazione)
          if (ore >= 0) {
            sommaOre = sommaOre + ore;
            risolti = risolti + 1;
          }
        }
      });

      const tempoMedioOre = risolti > 0 ? sommaOre / risolti : 0;

      res.json({
        totale: tickets.length,
        perStato: perStato,
        perPriorita: perPriorita,
        inRitardo: inRitardo,
        tempoMedioRisoluzioneOre: tempoMedioOre,
      });
    })
    .catch((err) => res.status(500).json({ error: "Errore nel calcolo delle statistiche" }));
});

module.exports = router;