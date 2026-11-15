// Lê mensagens (JSON) do stdin e devolve o resultado da versão JavaScript, para comparar com o Python.
const fs = require("fs");
const path = require("path");
const A = require(path.join(__dirname, "..", "docs", "antigolpe.js"));
const docs = path.join(__dirname, "..", "docs");
const det = A.criar(JSON.parse(fs.readFileSync(path.join(docs, "modelo.json"), "utf8")),
  JSON.parse(fs.readFileSync(path.join(docs, "regras.json"), "utf8")));
const textos = JSON.parse(fs.readFileSync(0, "utf8"));
const out = textos.map((t) => {
  const r = det.analisar(t);
  return { risco: r.risco, veredito: r.veredito, tipo: r.tipo, sinais: r.sinais.map((s) => s.id).sort(),
    links: r.links.map((a) => a.motivo) };
});
process.stdout.write(JSON.stringify(out));
