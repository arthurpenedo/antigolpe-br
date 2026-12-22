// antigolpe-br em JavaScript: mesma conta da versão Python (src/antigolpe), rodando no navegador.
// Nada sai do seu aparelho: a mensagem é analisada localmente.
// Funciona no navegador (window.Antigolpe) e no Node (module.exports), usado no teste de paridade.
(function (raiz) {
  "use strict";

  const RE_URL = new RegExp(
    "(?:https?://|www\\.)[^\\s]+|\\b[a-z0-9][a-z0-9-]*(?:\\.[a-z0-9-]+)*\\.(?:com|net|org|br|xyz|top|" +
    "click|online|site|info|shop|app|io|ly|me|co|cc|link|live|vip)(?:/[^\\s]*)?", "g");

  const OFICIAIS = {
    itau: "itau.com.br", bradesco: "bradesco.com.br", caixa: "caixa.gov.br", nubank: "nubank.com.br",
    santander: "santander.com.br", bb: "bb.com.br", bancodobrasil: "bb.com.br", correios: "correios.com.br",
    mercadolivre: "mercadolivre.com.br", inter: "bancointer.com.br", c6bank: "c6bank.com.br",
    picpay: "picpay.com", serasa: "serasa.com.br", detran: "detran.sp.gov.br", receita: "gov.br",
    gov: "gov.br", shopee: "shopee.com.br", magalu: "magazineluiza.com.br",
  };
  const FORA_DAS_MARCAS = new Set(["bb", "inter", "gov", "receita"]);
  const ENCURTADORES = new Set(["bit.ly", "tinyurl.com", "cutt.ly", "is.gd", "encurtador.com.br", "t.ly", "rb.gy",
    "shorturl.at", "abre.ai", "tiny.cc", "ow.ly", "s.id", "v.gd", "bit.do", "t.co"]);
  const TLDS = new Set(["xyz", "top", "click", "online", "site", "info", "shop", "live", "vip", "cc", "link"]);

  function base(ch) {
    const d = ch.normalize("NFD");
    const b = d ? Array.from(d)[0] : ch;
    const baixo = b.toLowerCase();
    return Array.from(baixo).length === 1 ? baixo : b;
  }

  // Minúsculo e sem acento preservando o comprimento em unidades UTF-16 (igual aos índices do JS).
  function minusculoSemAcento(texto) {
    let out = "";
    for (const ch of texto) {
      const b = base(ch);
      out += b.length === ch.length ? b : ch;
    }
    return out;
  }

  function tokens(texto) {
    let t = minusculoSemAcento(texto);
    t = t.replace(RE_URL, " linkurl ");
    t = t.replace(/r\$\s*/g, " reais ");
    t = t.replace(/\d+/g, " num ");
    t = t.replace(/[^a-z ]+/g, " ");
    return t.split(/\s+/).filter((p) => p.length >= 2);
  }

  function ngramas(toks) {
    const out = toks.slice();
    for (let i = 0; i + 1 < toks.length; i++) out.push(toks[i] + " " + toks[i + 1]);
    return out;
  }

  function distancia(a, b) {
    let ant = Array.from({ length: b.length + 1 }, (_, j) => j);
    for (let i = 1; i <= a.length; i++) {
      const at = [i];
      for (let j = 1; j <= b.length; j++) {
        at.push(Math.min(ant[j] + 1, at[j - 1] + 1, ant[j - 1] + (a[i - 1] !== b[j - 1] ? 1 : 0)));
      }
      ant = at;
    }
    return ant[b.length];
  }

  function dominio(link) {
    let d = link.replace(/^(?:https?:\/\/)?(?:www\.)?/, "");
    d = d.split(/[/?#:]/)[0];
    return d.replace(/^[.,;!)(]+|[.,;!)(]+$/g, "").toLowerCase();
  }

  function oficial(dom, of) { return dom === of || dom.endsWith("." + of); }

  function analisarLink(link) {
    const dom = dominio(link);
    const achados = [];
    if (!dom) return achados;
    if (Object.values(OFICIAIS).some((o) => oficial(dom, o))) return achados;
    if (ENCURTADORES.has(dom)) achados.push({ link, motivo: "link encurtado esconde o destino real", peso: 0.35 });
    if (/^(?:\d{1,3}(?:\.\d{1,3}){3}|\d{8,10}|0x[0-9a-f]{6,8})$/.test(dom)) achados.push({ link, motivo: "link aponta para um número IP, não para um site", peso: 0.5 });
    if (dom.startsWith("xn--") || dom.includes(".xn--")) achados.push({ link, motivo: "domínio com caracteres disfarçados (punycode)", peso: 0.5 });
    const tld = dom.split(".").pop();
    if (TLDS.has(tld)) achados.push({ link, motivo: `terminação .${tld}, comum em sites de golpe`, peso: 0.3 });
    const partes = dom.split(/[.-]/);
    for (const [marca, of] of Object.entries(OFICIAIS)) {
      if (FORA_DAS_MARCAS.has(marca)) continue;
      if (dom.includes(marca)) {
        achados.push({ link, motivo: `usa o nome '${marca}' mas não é o site oficial (${of})`, peso: 0.6 });
        break;
      }
      const lim = marca.length <= 5 ? 1 : 2;
      if (partes.some((p) => p.length >= marca.length - 1 && distancia(p, marca) > 0 && distancia(p, marca) <= lim)) {
        achados.push({ link, motivo: `domínio parecido com '${marca}' (possível imitação)`, peso: 0.6 });
        break;
      }
    }
    if ((dom.match(/-/g) || []).length >= 2) achados.push({ link, motivo: "domínio com muitos hífens", peso: 0.15 });
    return achados;
  }

  function analisarLinks(texto) {
    const norm = minusculoSemAcento(texto);
    const out = [];
    for (const m of norm.matchAll(RE_URL)) out.push(...analisarLink(m[0].replace(/[.,;!)]+$/, "")));
    return out;
  }

  function criar(modelo, regras) {
    const compiladas = [
      ...regras.regras.map((r) => ({ ...r, rx: new RegExp(r.padrao), protecao: false })),
      ...regras.protecoes.map((r) => ({ ...r, rx: new RegExp(r.padrao), protecao: true })),
    ];

    function vetor(texto) {
      const cont = new Map();
      for (const g of ngramas(tokens(texto))) {
        const i = modelo.vocab[g];
        if (i !== undefined) cont.set(i, (cont.get(i) || 0) + 1);
      }
      let norma = 0;
      const pesos = new Map();
      for (const [i, c] of cont) { const v = c * modelo.idf[i]; pesos.set(i, v); norma += v * v; }
      norma = Math.sqrt(norma) || 1;
      for (const [i, v] of pesos) pesos.set(i, v / norma);
      return pesos;
    }

    function probModelo(v) {
      let z = modelo.intercept;
      for (const [i, x] of v) z += modelo.coef[i] * x;
      return 1 / (1 + Math.exp(-z));
    }

    function probsTipo(v) {
      if (!modelo.tipos) return {};
      const zs = modelo.tipos_coef.map((linha, k) => {
        let z = modelo.tipos_intercept[k];
        for (const [i, x] of v) z += linha[i] * x;
        return z;
      });
      const topo = Math.max(...zs);
      const ex = zs.map((z) => Math.exp(z - topo));
      const total = ex.reduce((a, b) => a + b, 0);
      const out = {};
      modelo.tipos.forEach((t, k) => { out[t] = ex[k] / total; });
      return out;
    }

    function analisar(texto) {
      const norm = minusculoSemAcento(texto);
      const sinais = [];
      for (const r of compiladas) {
        const m = r.rx.exec(norm);
        if (m) sinais.push({ id: r.id, explicacao: r.explicacao, peso: r.peso, tipo: r.tipo, protecao: r.protecao,
          inicio: m.index, fim: m.index + m[0].length, trecho: texto.slice(m.index, m.index + m[0].length) });
      }
      const links = analisarLinks(texto);
      const v = vetor(texto);
      const pm = probModelo(v);
      let resto = 1;
      for (const s of sinais) if (!s.protecao) resto *= 1 - s.peso;
      for (const a of links) resto *= 1 - a.peso;
      let pr = 1 - resto;
      for (const s of sinais) if (s.protecao) pr *= 1 - s.peso;
      const risco = 0.5 * pm + 0.5 * pr;
      const veredito = risco >= 0.6 ? "golpe provável" : risco >= 0.35 ? "suspeito" : "sem sinais fortes";
      let tipo = null;
      if (veredito !== "sem sinais fortes") {
        const soma = { ...probsTipo(v) };
        for (const s of sinais) if (s.tipo && !s.protecao) soma[s.tipo] = (soma[s.tipo] || 0) + s.peso;
        if (links.length) soma.phishing = (soma.phishing || 0) + Math.max(...links.map((a) => a.peso));
        const chaves = Object.keys(soma);
        if (chaves.length) tipo = chaves.reduce((a, b) => (soma[b] > soma[a] ? b : a));
        // INSS/consignado que pede taxa é falso pagamento, mesmo com "parabéns" ou "você ganhou" junto
        if (sinais.some((s) => s.id === "beneficio_pagar_taxa")) tipo = "falso_pagamento";
      }
      let orientacao;
      if (tipo && regras.orientacoes[tipo]) orientacao = regras.orientacoes[tipo];
      else if (veredito === "sem sinais fortes") orientacao = "Nenhum sinal forte de golpe. Mesmo assim, desconfie de pedidos de dinheiro, código ou senha.";
      else orientacao = "Não clique em links, não passe códigos e confirme por outro canal antes de pagar.";
      return { risco, veredito, tipo, tipo_nome: tipo ? regras.tipos[tipo] : null, p_modelo: pm, p_regras: pr,
        sinais, links, orientacao };
    }

    return { analisar };
  }

  const api = { criar, tokens, minusculoSemAcento, analisarLinks };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.Antigolpe = api;
})(typeof window !== "undefined" ? window : globalThis);
