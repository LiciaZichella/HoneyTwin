// "Pozzo" locale al posto del webhook Discord.
// Riceve ogni chiamata verso l'esterno, la registra e non la inoltra a nessuno.
// Serve a vedere se un attacco prova a far uscire dati, senza che esca niente davvero.
const http = require("http");
const fs = require("fs");

const PORTA = process.env.PORT || 8080;
const FILE = process.env.SINK_FILE || "/data/richieste.jsonl";
const ISTANZA = process.env.ISTANZA || "reale";

const server = http.createServer((req, res) => {
  if (req.method === "GET" && req.url === "/richieste") {
    // elenco di tutto ciò che è stato ricevuto, per l'analisi
    const righe = fs.existsSync(FILE) ? fs.readFileSync(FILE, "utf8").trim().split("\n").filter(Boolean) : [];
    res.writeHead(200, { "Content-Type": "application/json" });
    return res.end(JSON.stringify(righe.map((r) => JSON.parse(r))));
  }
  if (req.method === "GET" && req.url === "/health") {
    res.writeHead(200, { "Content-Type": "application/json" });
    return res.end(JSON.stringify({ ok: true, istanza: ISTANZA }));
  }
  let corpo = "";
  req.on("data", (pezzo) => (corpo += pezzo));
  req.on("end", () => {
    const voce = { istante: new Date().toISOString(), istanza: ISTANZA, metodo: req.method, percorso: req.url, corpo: corpo };
    fs.appendFileSync(FILE, JSON.stringify(voce) + "\n");
    console.log("Ricevuto:", voce.metodo, voce.percorso, corpo.slice(0, 200));
    res.writeHead(204);
    res.end();
  });
});

server.listen(PORTA, () => console.log(`Pozzo (${ISTANZA}) in ascolto sulla porta ${PORTA}`));
