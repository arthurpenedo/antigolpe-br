# antigolpe-br 🛡️

**Cole a mensagem suspeita e veja se é golpe — e por quê.**

[![CI](https://github.com/arthurpenedo/antigolpe-br/actions/workflows/ci.yml/badge.svg)](https://github.com/arthurpenedo/antigolpe-br/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Licença](https://img.shields.io/badge/licen%C3%A7a-MIT-green)
![Custo](https://img.shields.io/badge/API%20paga-nenhuma-orange)

👉 **Demo:** https://arthurpenedo.github.io/antigolpe-br/ (roda no seu navegador; a mensagem não sai do aparelho)

<p align="center"><img src="docs/demo.png" width="480" alt="Demo do antigolpe-br detectando um golpe do falso parente"></p>

Detector explicável de golpes em mensagens de WhatsApp, SMS e e-mail em português: falsa central do banco,
falso parente com "número novo", falso boleto/Pix, vaga falsa de "curtir vídeos", taxa dos Correios, prêmio
falso, link que imita banco e pedido de app de acesso remoto. Ele não dá só uma nota: **destaca os trechos que
denunciam o golpe, diz o tipo e o que fazer**.

```
$ antigolpe "Oi pai, troquei de número, salva esse. Consegue me fazer um pix de 700? A chave é de um amigo"
GOLPE PROVÁVEL  risco 90/100
Tipo provável: Falso parente ou amigo com número novo
  + diz que trocou de número: "troquei de número"
  + pede Pix ou transferência: "fazer um pix"
  + pede pagamento em nome de terceiro: "chave é de um amigo"
O que fazer: Ligue para o número ANTIGO da pessoa ou faça uma pergunta que só ela saberia antes de qualquer Pix.
```

## Por que este projeto

Trabalhei no time de Treinamento e Monitoramento do atendimento de um grande banco. Golpe por mensagem é o tipo
de caso que chega no atendimento **depois** que o dinheiro já saiu, e quase sempre segue o mesmo roteiro: pressa,
autoridade falsa e um pedido (código, Pix, app). Esse roteiro dá para detectar antes, com regras que qualquer
pessoa entende e um modelo leve que roda até no celular, sem mandar a mensagem para servidor nenhum.

## Como funciona

```
mensagem ──► normalização (minúsculo, sem acento, mesmo comprimento) ──┬─► 25 regras explicáveis ─┐
                                                                       ├─► análise de links ──────┼─► nota de risco 0-100
                                                                       └─► modelo TF-IDF + LR ────┘   + tipo + trechos + orientação
```

| Peça | O que faz | Por que |
|---|---|---|
| **Regras** (`regras.py`) | 25 sinais (INSS/consignado com taxa, pede código, "conta segura", número novo, taxa para liberar dinheiro, app remoto…) + 2 sinais de proteção ("não compartilhe seu código") | Explicáveis e precisas: mostram o trecho exato |
| **Links** (`links.py`) | Encurtadores, IP no lugar de site, punycode, terminações arriscadas, domínios que imitam banco (distância de edição: `nubamk` ≈ `nubank`) | Phishing é metade dos golpes; nada é acessado na internet |
| **Modelo** (`treino.py`) | TF-IDF de palavras e pares + regressão logística (golpe x legítima) e um segundo classificador para o **tipo** | Pega o "jeitão" de golpe mesmo sem palavra-chave |

A nota final é a média do modelo com as regras. As regras são exportadas para JSON e o modelo vira um arquivo de
pesos, então **a mesma conta roda em Python e em JavaScript**; um teste no CI garante que as duas versões dão
exatamente o mesmo resultado nas 144 mensagens de teste.

## Resultados medidos

Não existe base pública e rotulada de mensagens de golpe em português, então o treino usa **3.056 mensagens
sintéticas** de 119 modelos de frase escritos a partir das tipologias divulgadas pela Febraban e pelo Banco Central
(com variação de nomes, valores, gírias, emojis e erros de digitação). Para não me enganar com isso, a avaliação
tem três camadas:

1. **Modelos de frase nunca vistos:** 25% dos modelos de frase ficam fora do treino.
2. **Conjunto de desenvolvimento** (`data/manual.jsonl`, 84 mensagens escritas à mão): usado para ajustar regras.
3. **Conjunto cego** (`data/cego.jsonl`, 60 mensagens escritas à mão): commitado **antes** de qualquer ajuste
   (dá para conferir no histórico do git) e nunca usado para ajustar nada. **É o número que vale.**

**Conjunto cego (33 golpes, 27 legítimas, com casos difíceis como família pedindo Pix de verdade):**

| Abordagem | Pega golpes (recall) | Precisão | Falso alarme | F1 |
|---|---|---|---|---|
| Só regras | 57,6% | 95,0% | 3,7% | 0,717 |
| Só modelo | 100% | 89,2% | 14,8% | 0,943 |
| **Regras + modelo** (alerta: "suspeito" ou "golpe provável") | **93,9%** | 88,6% | 14,8% | 0,912 |
| **Regras + modelo** (só "golpe provável") | 63,6% | **100%** | **0%** | 0,778 |

- Quando diz **"golpe provável", acertou 100%** das vezes no conjunto cego (21 de 21).
- O **tipo de golpe** veio certo em **93,5%** dos golpes detectados.
- Tempo: **~1,3 ms por mensagem** em Python, num notebook comum.
- Números gerados por `antigolpe treinar` → [`relatorios/metricas.json`](relatorios/metricas.json).

Honestidade sobre o resultado: no cego, o modelo sozinho teve F1 maior que a combinação. A combinação fica porque
ela **explica** o resultado (trechos e tipo) e porque o nível "golpe provável" não teve nenhum falso alarme. Os
6 erros do cego estão listados em `relatorios/metricas.json` (`erros_cego`), por exemplo um SMS legítimo de código
do banco marcado como "suspeito" e um golpe do "motoboy que busca o cartão" que passou.

## Como rodar

```bash
git clone https://github.com/arthurpenedo/antigolpe-br && cd antigolpe-br
pip install -e .                         # detector: zero dependências
antigolpe "Sua encomenda está retida. Pague a taxa em correios-rastreio.xyz"
antigolpe --json "texto"                 # saída em JSON
echo "texto" | antigolpe                 # via stdin

pip install -e ".[dev]"                  # treino, testes e API
antigolpe treinar                        # gera dados, treina, avalia e exporta para a demo
pytest -q                                # 54 testes, inclui paridade Python x JavaScript (precisa de Node)
uvicorn api:app                          # API: POST /analisar {"texto": "..."}
```

Uso como biblioteca:

```python
from antigolpe import analisar

r = analisar("Aqui é da central de segurança. Me passe o código que chegou por SMS.")
r.veredito, r.tipo, round(r.risco, 2)   # ('golpe provável', 'falsa_central', 0.9)
r.para_dict()["sinais"]                 # trechos e explicações
```

## Estrutura

```
src/antigolpe/
  texto.py      normalização compartilhada (preserva posições para destacar trechos)
  regras.py     25 sinais de golpe + 2 de proteção, com tipo, peso e explicação
  links.py      análise offline de links
  detector.py   junta tudo; roda sem scikit-learn
  dados.py      gerador de mensagens sintéticas rotuladas
  treino.py     TF-IDF + regressão logística, exportados para JSON
  avaliacao.py  as três camadas de avaliação
docs/           demo web estática (GitHub Pages) com o mesmo detector em JavaScript
data/           conjuntos escritos à mão (desenvolvimento e cego)
api.py          API FastAPI opcional
```

## Limites

- **Dados sintéticos.** O modelo aprendeu com frases que eu escrevi a partir de alertas públicos. Golpista muda o
  texto o tempo todo; mensagens reais vão ter jeitos de escrever que não estão aqui.
- **60 mensagens no cego é pouco.** Cada erro vale ~1,7 ponto percentual. Os números são uma estimativa, não uma
  garantia.
- **Falso alarme de ~15%** no nível "suspeito": mensagens legítimas que falam de código, entrega ou banco às vezes
  acendem a luz amarela. Para alerta ao usuário isso é aceitável; para bloquear mensagem, não.
- Só texto. Áudio, imagem de boleto e o número de quem enviou não entram na análise.
- Não substitui o banco: na dúvida, ligue para o número no verso do cartão.

## Próximos passos

- Coletar mensagens reais (com consentimento e anonimizadas, ver [lgpd-guard](https://github.com/arthurpenedo/lgpd-guard)) para um conjunto de teste de verdade.
- Comparar com um modelo aberto pequeno (Qwen 0.5B via Ollama) como juiz de segunda opinião.
- Bot de WhatsApp/Telegram: encaminhou, recebeu a análise.

---

Feito por [Arthur Penedo](https://www.linkedin.com/in/arthurpenedo) · MIT · 100% gratuito, sem API paga.
