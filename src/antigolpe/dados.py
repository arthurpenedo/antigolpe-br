"""Gerador de mensagens sintéticas rotuladas (golpe x legítima).

Não existe base pública e aberta de mensagens de golpe em português com licença clara, então o
treino usa modelos de frase escritos a partir das tipologias divulgadas pela Febraban e pelo Banco
Central, com variação de nomes, valores, gírias, emojis e erros de digitação. Cada mensagem guarda o
`grupo` (o modelo de frase que a gerou) para a avaliação separar treino e teste por grupo: o modelo
é testado em frases que ele nunca viu, não em variações das mesmas frases.

Mensagens legítimas incluem casos difíceis de propósito: banco avisando "não compartilhe o código",
família pedindo Pix de verdade, cobrança real, rastreio real.
"""

from __future__ import annotations

import random
import re

NOMES = ["Ana", "Bruno", "Carla", "Diego", "Fernanda", "Gabriel", "Juliana", "Lucas", "Marcos", "Patrícia",
         "Rafael", "Simone", "Thiago", "Vanessa", "João", "Larissa", "Pedro", "Camila"]
PARENTES = ["mãe", "pai", "tia", "tio", "vó", "filho", "filha", "amiga", "mano", "prima"]
BANCOS = ["Itaú", "Bradesco", "Caixa", "Nubank", "Santander", "Banco do Brasil", "Inter", "C6"]
LOJAS = ["Mercado Livre", "Shopee", "Magalu", "Amazon", "Americanas"]
LINKS_FALSOS = ["bit.ly/3xK9pQa", "itau-seguranca-app.com", "nubank-desbloqueio.online", "atualiza-bradesco.site",
                "correios-rastreio.xyz", "caixa-tem.click", "cutt.ly/pontos", "santander-token.info",
                "taxa-correios.top", "187.45.12.9/login", "nubamk.com.br/acesso", "premio-magalu.shop",
                "shorturl.at/kLm2x", "encurtador.com.br/aB3", "receita-cpf-regulariza.com"]
LINKS_OFICIAIS = ["itau.com.br", "nubank.com.br", "correios.com.br", "mercadolivre.com.br", "bb.com.br",
                  "caixa.gov.br", "gov.br/receitafederal"]
PRODUTOS = ["fone", "tênis", "celular", "livro", "air fryer", "camiseta", "notebook"]
EMOJIS = ["", "", "", " 🙏", " 😢", " ⚠️", " 🚨", " 😊", " 👍", " 🎉", " ❤️"]


def _valor(r: random.Random) -> str:
    v = r.choice([47, 89, 150, 280, 350, 499, 780, 1200, 1500, 1890, 2400, 3200, 4999])
    return r.choice([f"R$ {v},00", f"R${v}", f"{v} reais", f"R$ {v:,}".replace(",", ".")])


def _cod(r: random.Random) -> str:
    return "".join(r.choice("0123456789") for _ in range(6))


GOLPES: dict[str, list[str]] = {
    "falsa_central": [
        "{banco}: acesso de novo aparelho detectado. Se não foi você, responda com o código que enviamos para cancelar.",
        "Compra de {valor} aprovada no cartão final {cod4}. Não reconhece? Ligue agora 0800 {cod4} 2210, atendimento 24h.",
        "Não precisa ir na agência, o gerente de lá não sabe desse processo. Resolvemos tudo por telefone mesmo.",
        "Vou te passar para o setor de segurança. Quando chegar o SMS com o código, lê ele pra mim que eu cancelo a compra.",
        "{banco}: identificamos uma compra suspeita de {valor} no seu cartão. Se não reconhece, responda NÃO "
        "e aguarde a ligação da central de segurança.",
        "Aqui é da central de segurança do {banco}. Para cancelar a transação não reconhecida, me informe o "
        "código que chegou por SMS agora.",
        "Olá {nome}, sou {nome2}, gerente da sua conta no {banco}. Detectamos acesso indevido. Precisamos "
        "transferir seu saldo para uma conta segura imediatamente.",
        "Alerta {banco}: Pix de {valor} não autorizado foi agendado. Para bloquear ligue já para 0800 591 {cod4}.",
        "Sr(a) {nome}, seu cartão foi clonado. Vamos enviar um motoboy para buscar o cartão, digite a senha de 4 "
        "digitos para confirmar o cancelamento.",
        "Departamento de prevenção a fraudes do {banco}: confirme o número do cartão e o código de segurança "
        "para estornar a compra de {valor}.",
        "{banco} informa: seu acesso será bloqueado hoje. Para evitar o bloqueio passe o token que você "
        "recebeu pra mim que eu faço a liberação.",
        "Prezado cliente, houve tentativa de invasão. Não comente com a agência por segurança, o processo é "
        "sigiloso. Transfira {valor} para a conta de proteção indicada.",
    ],
    "falso_parente": [
        "{parente}, sou eu! Me meti numa encrenca e preciso de {valor} hoje. Não conta pro pai, depois te explico",
        "Oi {parente}, to num número emprestado, o meu descarregou. Me empresta {valor}? Te pago amanhã sem falta",
        "Oi {parente}, troquei de número, salva esse aqui{emoji}",
        "{parente} é eu, meu celular quebrou, esse é meu número novo. Consegue me fazer um pix de {valor}? Te "
        "devolvo amanhã",
        "Oi, tudo bem? Aqui é o {nome}, perdi meu chip. Tô precisando pagar uma conta urgente e meu app não tá "
        "funcionando, faz um pix pra mim? A chave é de um amigo",
        "{parente}, mudei de número! Me ajuda numa coisa? Preciso pagar um fornecedor hoje ainda e não tô "
        "conseguindo transferir, faz pra mim que eu te passo depois",
        "Oii {parente} salva meu número novo, depois te explico. Pode fazer uma transferência de {valor}? É "
        "urgente, não fala pra ninguém por enquanto",
        "Esse é meu novo número {parente}. O outro roubaram. To sem acesso ao banco, manda {valor} nesse pix aqui "
        "que é da minha amiga",
    ],
    "falso_pagamento": [
        "Já fiz o pix do produto, olha o comprovante aí. Meu motoboy passa pra retirar em 30 minutos.",
        "Seu empréstimo de {valor2} foi aprovado! Para liberar o depósito pague a taxa de IOF de {valor}.",
        "Quero comprar. Paguei pelo site de pagamento seguro, confirme o recebimento no link {link} para liberar o valor.",
        "Olá {nome}, seu boleto com desconto de 70% está disponível só hoje. Acesse {link} e quite sua dívida.",
        "Fiz um pix de {valor} pra você por engano, valor errado. Pode devolver pra essa chave por favor?{emoji}",
        "Segunda via da sua fatura {banco} com desconto: clique no link {link} e pague até as 18h.",
        "Acordo Serasa: quite sua dívida com desconto de 90%. Último dia! Pague pelo link {link}",
        "Oi, paguei a mais no seu produto, transferi {valor} a mais. Me manda de volta o valor que sobrou?",
        "Sua conta de luz está atrasada e será cortada amanhã. Novo boleto atualizado no whatsapp, clique: {link}",
    ],
    "falsa_vaga": [
        "Ganhe por cada like! Trabalho simples dando like em vídeos, pagamento na hora via pix. Chama aqui",
        "Missão do dia concluída 🎉 Entre no grupo VIP do Telegram e ganhe retorno de 40% nas próximas tarefas.",
        "Você chegou ao nível 2. Para sacar seus {valor} faça a recarga de {valor2} e desbloqueie o próximo nível.",
        "Olá! Vaga home office: ganhe de R$ 200 a R$ 800 por dia curtindo vídeos no YouTube. Responda SIM.",
        "Oi {nome}, vi seu currículo. Temos trabalho pelo celular avaliando produtos da {loja}, ganhe {valor} "
        "por dia. Chama no zap!",
        "Parabéns, você foi selecionado para a vaga de assistente. Para garantir sua vaga pague a taxa de "
        "cadastro de {valor}.",
        "Tarefa concluída! Seu saldo é {valor}. Para sacar seus ganhos faça um depósito de {valor2} e libere o "
        "saque.",
        "Renda extra de 300 reais diários seguindo perfis no Instagram. Trabalhe de casa e ganhe já! {link}",
        "Recrutadora da {loja} aqui. Estamos contratando para avaliar hotéis online, ganhe por hora. Pagamento "
        "no mesmo dia{emoji}",
    ],
    "taxa_entrega": [
        "Correios: sua encomenda está retida na fiscalização. Pague a taxa de importação de {valor} em {link}",
        "Seu pacote não pode ser entregue por endereço incompleto. Atualize em {link} e pague a tarifa de "
        "reenvio de R$ 4,90.",
        "Objeto BR{cod}BR aguardando pagamento do imposto. Evite a devolução: {link}",
        "{loja}: seu pedido foi taxado na alfândega. Regularize o pagamento hoje para liberação: {link}",
    ],
    "premio": [
        "Seu número foi premiado na promoção da {loja}! Prêmio de {valor}. Fale com nosso atendente para receber.",
        "Você ganhou um vale-compras de {valor}! Responda a pesquisa e resgate hoje.",
        "Parabéns {nome}! Você foi sorteado e ganhou um iPhone 15. Para receber pague apenas o frete em {link}",
        "Seus 12.450 pontos {banco} expiram hoje! Resgate agora em {link}{emoji}",
        "Você foi contemplado no sorteio da {loja}! Prêmio de {valor}. Pague a taxa de liberação para receber.",
        "Saldo de cashback de {valor} disponível. Resgate antes que expire: {link}",
        "{nome}, você tem um valor a receber do governo! Consulte e saque pelo link {link}",
    ],
    "phishing": [
        "{banco}: seu dispositivo foi desconectado. Reative seu acesso em {link}",
        "Prezado cliente, sua chave Pix será cancelada. Atualize seus dados em {link} para evitar o "
        "cancelamento.",
        "Receita Federal: seu CPF está irregular e será suspenso. Regularize seu CPF em {link}",
        "Detectamos pendência no seu cadastro {banco}. Confirme seus dados no link abaixo em até 24 horas: "
        "{link}",
        "Token desatualizado. Atualize seu token {banco} agora para continuar usando o app: {link}",
        "Sua conta será bloqueada por falta de recadastramento. Acesse {link}{emoji}",
    ],
    "acesso_remoto": [
        "Sou do suporte técnico, preciso acessar seu celular remotamente para remover o vírus. Baixe o app que te mandei.",
        "Para concluir o cancelamento vamos espelhar a tela do seu celular. Instale o app indicado pela loja de aplicativos.",
        "Para resolver o problema da sua conta instale o aplicativo de suporte AnyDesk e me passe o número que "
        "aparecer.",
        "Aqui é do suporte do {banco}. Baixe o app de segurança neste link {link} para proteger sua conta.",
        "Senhor, para cancelar a compra preciso de acesso remoto ao seu celular. Instale o TeamViewer por favor.",
    ],
}

LEGITIMAS: dict[str, list[str]] = {
    "codigo_oficial": [
        "{banco}: seu código de verificação é {cod}. Não compartilhe este código com ninguém. O {banco} nunca "
        "pede este código por telefone.",
        "{cod} é seu código de acesso. Nunca informe a ninguém, nem a funcionários do banco.",
        "Seu código para entrar no app é {cod}. Se não foi você, ignore esta mensagem.",
        "{loja}: use o código {cod} para confirmar seu login. Válido por 10 minutos.",
    ],
    "aviso_banco": [
        "{banco}: seu Pix agendado de {valor} para {nome} foi realizado.",
        "{banco}: seu limite foi aumentado para {valor}. Consulte no app.",
        "{banco}: Pix de {valor} enviado para {nome} às {hora}.",
        "{banco}: transferência recebida de {valor}. Saldo atualizado no app.",
        "{banco}: compra aprovada de {valor} em {loja}, cartão final {cod4}. Não reconhece? Ligue para o número "
        "no verso do seu cartão.",
        "{banco}: Pix de {valor} recebido de {nome}. Confira no app oficial.",
        "Sua fatura {banco} de {valor} vence dia 10. Pague pelo app oficial ou no internet banking.",
        "{banco} informa: nunca pedimos senha, código ou transferência por telefone. Em caso de dúvida, use o "
        "app oficial.",
        "Transferência de {valor} realizada para {nome}. Comprovante disponível no aplicativo.",
        "Seu cartão novo foi enviado e chega em até 7 dias úteis. Desbloqueie pelo app oficial.",
    ],
    "familia": [
        "{parente}, faz um pix de {valor} pra mim? É pra excursão da escola, a chave é meu cpf",
        "Galera, o rateio do presente deu {valor} pra cada, manda o pix pra mim",
        "Quem ainda não pagou o churrasco faz o pix pra mim, {valor} cada",
        "{parente} me empresta {valor} até sexta? Meu salário atrasou",
        "Já te devolvi o dinheiro, olha no extrato",
        "{parente}, me manda {valor} no pix pra eu pagar a academia? Te devolvo sexta{emoji}",
        "Oi {parente}! Chego às 19h, quer que eu passe no mercado?",
        "Fiz o pix do aluguel agora, olha aí se caiu",
        "{parente} não esquece do aniversário da vó domingo, leva o bolo{emoji}",
        "Te mandei {valor} da pizza de ontem, a chave é o meu celular mesmo né",
        "Bom dia {parente}! Dormiu bem? Hoje tem consulta às 15h, não esquece",
        "Consegue me emprestar o carro amanhã? Devolvo com tanque cheio",
        "Paguei a conta de luz, tá no grupo o comprovante",
    ],
    "trabalho": [
        "Bom dia pessoal, reunião às 10h na sala 3. Tragam o relatório de vendas.",
        "{nome}, consegue revisar a planilha até amanhã? Tem uma diferença no fechamento de {valor}.",
        "Olá {nome}, obrigado pela candidatura. Gostaríamos de agendar uma entrevista na terça às {hora}. "
        "Pode confirmar?",
        "O pagamento do salário cai dia 5. Holerite disponível no portal do RH.",
        "Pessoal, o almoço de fim de ano vai ser dia 20. Confirmem presença com a {nome}.",
    ],
    "compra": [
        "Seu pedido #{cod} foi entregue. Esperamos que goste!",
        "{loja}: seu pacote foi entregue. Confirme o recebimento no app.",
        "Seu pedido saiu para entrega! O entregador chega em 20 minutos.",
        "{loja}: seu pedido de {produto} foi enviado! Acompanhe a entrega pelo app.",
        "Correios: objeto BR{cod}BR saiu para entrega. Rastreie em correios.com.br",
        "Seu {produto} chega amanhã entre 8h e 18h. Não é preciso pagar nada na entrega.",
        "{loja}: avalie sua compra de {produto} e ajude outros compradores.",
        "Pedido confirmado! Pagamento de {valor} aprovado. Obrigado por comprar na {loja}.",
        "Olá, aqui é o entregador, estou na portaria com sua encomenda da {loja}.",
    ],
    "marketing": [
        "{loja}: Black Friday com até 50% off em {produto}. Confira no app.",
        "Promoção do fim de semana: pizza grande por {valor}. Peça pelo nosso cardápio.",
        "Sua assinatura foi renovada com sucesso. Valor de {valor} cobrado no cartão final {cod4}.",
        "{banco}: aproveite cashback de 5% em compras no débito este mês. Mais informações no app oficial.",
    ],
    "cobranca_real": [
        "Olá {nome}, sua mensalidade de {valor} vence amanhã. O boleto está disponível na área do aluno.",
        "Lembrete: sua consulta de amanhã às {hora} está confirmada. Responda 1 para manter ou 2 para remarcar.",
        "Condomínio: boleto de novembro disponível no portal do morador. Vencimento dia 10.",
        "Oi {nome}, tudo certo para a entrega do {produto}? O pix pode ser feito no ato, combinado?",
    ],
    "conversa": [
        "Você tem um novo seguidor no Instagram",
        "{nome} curtiu sua foto",
        "Vou atrasar uns 15 minutos, trânsito tá parado",
        "Amanhã tem churrasco na casa do {nome}, bora?",
        "Bora ver o jogo hoje? Começa às 21h",
        "Kkkkk viu o vídeo que mandei no grupo?",
        "Chegou bem? Me avisa",
        "Valeu pela ajuda ontem, {nome}!{emoji}",
        "Alguém tem o contato do eletricista? O chuveiro queimou",
        "Saiu a nota da prova, passei!{emoji}",
    ],
}

GIRIAS = [(r"\bvocê\b", "vc"), (r"\bporque\b", "pq"), (r"\btambém\b", "tb"), (r"\bpara\b", "pra"),
          (r"\bestou\b", "tô"), (r"\bpor favor\b", "pfv")]


def _variar(texto: str, r: random.Random) -> str:
    if r.random() < 0.35:
        for padrao, troca in GIRIAS:
            texto = re.sub(padrao, troca, texto, flags=re.IGNORECASE)
    if r.random() < 0.15:
        texto = texto.lower()
    if r.random() < 0.08:
        texto = texto.upper()
    if r.random() < 0.15 and len(texto) > 20:  # erro de digitação: troca duas letras vizinhas
        i = r.randrange(1, len(texto) - 2)
        if texto[i].isalpha() and texto[i + 1].isalpha():
            texto = texto[:i] + texto[i + 1] + texto[i] + texto[i + 2:]
    return texto


def _preencher(modelo: str, r: random.Random, legitima: bool) -> str:
    n1, n2 = r.sample(NOMES, 2)
    texto = modelo.format(
        nome=n1, nome2=n2, parente=r.choice(PARENTES), banco=r.choice(BANCOS), loja=r.choice(LOJAS),
        valor=_valor(r), valor2=_valor(r), cod=_cod(r), cod4=_cod(r)[:4], produto=r.choice(PRODUTOS),
        link=r.choice(LINKS_OFICIAIS if legitima else LINKS_FALSOS), hora=r.choice(["9h", "14h", "16h30"]),
        emoji=r.choice(EMOJIS),
    )
    return _variar(texto, r)


def gerar(n_por_modelo: int = 30, semente: int = 42) -> list[dict]:
    """Gera mensagens rotuladas. `grupo` identifica o modelo de frase de origem."""
    r = random.Random(semente)
    linhas: list[dict] = []
    for rotulo, base in ((1, GOLPES), (0, LEGITIMAS)):
        for tipo, modelos in base.items():
            for k, modelo in enumerate(modelos):
                vistos: set[str] = set()
                for _ in range(n_por_modelo * 3):
                    if len(vistos) >= n_por_modelo:
                        break
                    t = _preencher(modelo, r, legitima=rotulo == 0)
                    if t in vistos:
                        continue
                    vistos.add(t)
                    linhas.append({"texto": t, "golpe": rotulo, "tipo": tipo if rotulo else None,
                                   "categoria": tipo, "grupo": f"{tipo}:{k}"})
    r.shuffle(linhas)
    return linhas
