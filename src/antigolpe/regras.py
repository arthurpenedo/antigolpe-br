"""Sinais de golpe escritos como regras explicáveis.

Cada regra tem um padrão (aplicado no texto minúsculo e sem acento), um peso entre 0 e 1, o tipo de
golpe que ela indica e uma explicação em linguagem simples. Os padrões usam só a sintaxe comum a
Python e JavaScript, porque são exportados para a demo web sem reescrever.

Tipologia baseada nos alertas públicos da Febraban e do Banco Central sobre golpes mais comuns
(falsa central, falso parente, falso boleto, falsas vagas, taxa de entrega, phishing de banco).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

TIPOS = {
    "falsa_central": "Falsa central do banco",
    "falso_parente": "Falso parente ou amigo com número novo",
    "falso_pagamento": "Falso boleto, Pix ou comprovante",
    "falsa_vaga": "Falsa vaga ou renda extra por tarefas",
    "taxa_entrega": "Falsa taxa de entrega ou encomenda retida",
    "premio": "Falso prêmio, sorteio ou resgate de pontos",
    "phishing": "Link falso para 'atualizar cadastro'",
    "acesso_remoto": "Pedido para instalar app de acesso remoto",
}

ORIENTACOES = {
    "falsa_central": "Desligue e ligue você mesmo para o número no verso do cartão ou abra o app oficial. "
    "Banco nunca pede senha, código nem transferência para 'conta segura'.",
    "falso_parente": "Ligue para o número ANTIGO da pessoa ou faça uma pergunta que só ela saberia "
    "antes de qualquer Pix.",
    "falso_pagamento": "Confira o boleto ou o Pix só no app oficial da empresa e veja se o nome do "
    "recebedor bate. Não pague por link recebido em mensagem.",
    "falsa_vaga": "Empresa séria não cobra para você trabalhar nem paga para 'curtir vídeos'. "
    "Se pedirem depósito para liberar ganhos, é golpe.",
    "taxa_entrega": "Rastreie a encomenda só no site oficial digitando o código. "
    "Os Correios não cobram taxa por SMS ou WhatsApp.",
    "premio": "Se você não se inscreveu, não ganhou. Não informe dados nem pague 'taxa de resgate'.",
    "phishing": "Não clique. Digite você mesmo o endereço do banco ou use o app oficial.",
    "acesso_remoto": "Nunca instale app de acesso remoto a pedido de quem ligou ou mandou mensagem: "
    "isso entrega o controle do seu celular.",
}


@dataclass(frozen=True)
class Regra:
    id: str
    padrao: str
    peso: float
    tipo: str | None
    explicacao: str


REGRAS: list[Regra] = [
    Regra("pede_codigo",
          r"\b(passa|passe|manda|mande|envia|envie|informa|informe|digita|digite|fala|confirma|confirme|responda com"
          r"|le|leia|diga|dita)\b[a-z ]{0,20}(codigo|token|senha|numero que (chegou|recebeu|aparecer))"
          r"|(codigo|numero)[a-z ]{0,30}(le|leia|fala|diz|dita) (ele |o )?(pra mim|para mim)"
          r"|(codigo|token)[a-z ]{0,30}(que (chegou|recebeu|enviamos|foi enviado)|por sms)[a-z ,]{0,30}"
          r"(pra mim|para mim|aqui|me (passa|manda|envia)|informe|confirme)",
          0.75, "falsa_central", "pede código, token ou senha"),
    Regra("dados_cartao", r"(numero do cartao|codigo de seguranca|cvv|senha do cartao|senha de [0-9]+ digitos"
          r"|data de validade)", 0.6, "falsa_central", "pede dados do cartão"),
    Regra("compra_suspeita", r"(compra|transacao|transferencia|pix|movimentacao)[a-z ]{0,25}"
          r"(suspeita|nao reconhecida|indevida|nao autorizada)|reconhece (essa|esta|a) (compra|transacao)",
          0.5, "falsa_central", "fala de compra suspeita para assustar"),
    Regra("central_falsa", r"(central|setor|departamento|gerencia) de (seguranca|fraude|prevencao)"
          r"|gerente (do banco|da sua conta)", 0.35, "falsa_central", "se apresenta como setor de segurança"),
    Regra("conta_segura", r"conta (segura|de seguranca|protegida|transitoria|de custodia|de protecao)|(transferir|transfira|mover)"
          r"[a-z ]{0,20}(saldo|dinheiro)[a-z ]{0,20}(proteger|seguranca)",
          0.85, "falsa_central", "pede para mover dinheiro para uma 'conta segura'"),
    Regra("numero_novo", r"(troquei|mudei|perdi|roubaram|quebrou|novo)[a-z ]{0,12}(de numero|o numero|meu numero|"
          r"o celular|meu celular|o chip|numero novo|esse numero)|(esse|este) (e|eh) (meu|o meu) (numero )?novo"
          r"|salva (esse|este|meu) (numero|contato)|numero novo", 0.55, "falso_parente",
          "diz que trocou de número"),
    Regra("pede_pix", r"(faz|faca|manda|mande|envia|transfere|transfira|consegue fazer|pode fazer|me empresta)"
          r"[a-z ]{0,20}(um pix|o pix|pix|transferencia|deposito)|chave pix", 0.3, "falso_parente",
          "pede Pix ou transferência"),
    Regra("pagar_terceiro", r"(conta|pix|chave)[a-z ]{0,25}(de um amigo|da minha amiga|do meu amigo|"
          r"de outra pessoa|do fornecedor|no nome de)|(nao|nao ta|nao esta) (consigo|conseguindo) "
          r"(fazer|mandar|transferir)", 0.45, "falso_parente", "pede pagamento em nome de terceiro"),
    Regra("urgencia", r"\b(urgente|urgencia|imediatamente|agora mesmo|o quanto antes|ultimas horas|ultimo dia"
          r"|em ate [0-9]+ (horas|minutos)|hoje ainda|ainda hoje|so ate hoje)\b",
          0.25, None, "cria pressa para você não pensar"),
    Regra("ameaca_bloqueio", r"(sera|vai ser|sera definitivamente|serao) (bloquead|cancelad|suspens|"
          r"encerrad|negativad)[a-z]*|(bloqueio|suspensao|cancelamento) (da|de) (sua )?(conta|cpf|cartao|chave)"
          r"|evite (o )?(bloqueio|cancelamento|multa)", 0.4, None, "ameaça bloquear conta ou CPF"),
    Regra("sigilo", r"nao (conte|fala|fale|comente|avise|ligue)[a-z ]{0,25}(ninguem|banco|gerente|agencia|"
          r"familia|pai|mae)|(e|eh) segredo|entre nos|nao (conta|conte) (pro|pra|para)"
          r"|nao (vai|va|precisa ir) (na|a|ate a) agencia|(agencia|gerente)[a-z ]{0,25}nao sabe", 0.5, None, "pede segredo"),
    Regra("acesso_remoto", r"anydesk|teamviewer|rustdesk|acesso remoto|(instal|baix)[a-z]* (o |um |esse )?"
          r"(app|aplicativo)[a-z ]{0,20}(suporte|seguranca|protecao|atendimento)|remotamente|espelhar a tela"
          r"|(baixa|baixe|instala|instale) o (app|aplicativo) que (te )?(mandei|enviei|vou te (mandar|enviar))",
          0.8, "acesso_remoto", "pede para instalar app de acesso remoto"),
    Regra("atualizar_cadastro", r"(atualiz|regulariz|confirm|valid|recadastr|reativ|desbloque)[a-z]* "
          r"(seu |o seu |os seus |seus )?(cadastro|dados|conta|acesso|token|dispositivo|chave pix|cpf)",
          0.4, "phishing", "pede para atualizar ou confirmar dados"),
    Regra("pontos_expiram", r"(pontos|milhas|cashback|saldo de pontos)[a-z ]{0,30}"
          r"(expira|vencem|vence|serao perdidos|resgat)", 0.45, "premio", "diz que seus pontos vão expirar"),
    Regra("premio", r"(voce|vc) (foi|esta|ta) (sorteado|selecionado|premiado|contemplado)|parabens[a-z ,!]{0,30}"
          r"(ganhou|premio|sorteado|contemplado)|(ganhou|receber) (um|uma|o) (premio|iphone|pix de|bonus)"
          r"|taxa de (resgate|liberacao)|(numero|cpf|telefone) foi (premiado|sorteado|contemplado)"
          r"|(voce|vc) ganhou (um|uma)", 0.55, "premio", "promete prêmio que você não pediu"),
    Regra("renda_tarefa", r"(curtir|curtindo|avaliar|avaliando|assistir|seguir)[a-z ]{0,20}(videos|produtos|"
          r"perfis|hoteis|youtube|tiktok|instagram|contas)|(dando|dar|der) (like|curtida)|tarefa vip|missoes"
          r"|nivel [0-9][a-z ]{0,30}(sacar|saque)|retorno de [0-9]+ ?%|(ganhe|ganhar|renda (extra )?de) (ate )?(r\$|reais|[0-9])"
          r"[0-9a-z .,]{0,15}(por dia|por hora|diarios)|trabalhe (de casa|pelo celular)[a-z ]{0,20}"
          r"(ganhe|ganhando)", 0.6, "falsa_vaga", "promete dinheiro fácil por tarefas simples"),
    Regra("deposito_para_ganhar", r"(deposit|recarreg|investi|pag)[a-z]* [a-z ]{0,20}(liberar|sacar|"
          r"desbloquear|receber) (seus |os seus |o seu |seu )?(ganhos|saque|comissao|lucro|premio|salario)"
          r"|taxa de (cadastro|inscricao|uniforme|treinamento)",
          0.7, "falsa_vaga", "pede dinheiro para liberar ganhos"),
    Regra("taxa_entrega", r"(encomenda|pacote|objeto|pedido|mercadoria)[a-z ]{0,30}(retid|taxad|aguardando "
          r"pagamento|nao (pode|pode ser) entregue|tributad|fiscalizad)|(taxa|tarifa|imposto) (de )?"
          r"(importacao|alfandega|entrega|reenvio|liberacao|despacho)", 0.6, "taxa_entrega",
          "fala de encomenda retida ou taxa de entrega"),
    Regra("boleto_falso", r"(segunda via|2a via|boleto atualizado|novo boleto|boleto com desconto|quitar)"
          r"[a-z ]{0,40}(desconto|ultimo dia|link|whatsapp|clique|acesse)|acordo[a-z ]{0,20}(desconto de "
          r"[0-9]+|ate [0-9]+%)", 0.35, "falso_pagamento", "oferece boleto ou acordo por mensagem"),
    Regra("comprovante_falso", r"(paguei|pix|transferi|mandei)[a-z ]{0,20}(a mais|valor errado|por engano)"
          r"[a-z ,]{0,40}(devolve|devolver|estorna|me manda|retorna)", 0.6, "falso_pagamento",
          "diz que pagou a mais e pede devolução"),
    Regra("ligue_numero", r"(ligue|ligar|chame|contate|fale com)[a-z ]{0,30}(0800|0300|whatsapp|wpp|zap)"
          r"[0-9 ()-]{0,6}[0-9]{4}", 0.35, "falsa_central", "manda ligar para um número que veio na própria mensagem"),
    Regra("retirada_rapida", r"(comprovante|ja (fiz|paguei|transferi))[a-z ,.]{0,60}(motorista|motoboy|entregador|"
          r"uber)[a-z ]{0,20}(busca|buscar|retira|retirar|passa)", 0.5, "falso_pagamento",
          "mostra 'comprovante' e já quer retirar o produto"),
    Regra("beneficio_pagar_taxa", r"\b(inss|consignado|aposentad[a-z]*|pensionista|beneficio)\b[^!?\n]{0,80}"
          r"\b(pague|pagar|deposite|depositar|deposito|seguro|tarifa|taxa(?! de juros))\b", 0.85, "falso_pagamento",
          "fala de INSS ou consignado e pede taxa, seguro ou depósito"),
    Regra("pagar_antes_liberar", r"(para|pra) (liberar|receber|depositar|o deposito)[a-z0-9 ,.]{0,40}"
          r"(pagar|pague|pagamento de) (a |o |uma |um )?(tarifa|taxa|seguro|iof|frete|envio)", 0.6,
          "falso_pagamento", "pede pagamento antecipado para liberar dinheiro ou prêmio"),
    Regra("clique_link", r"(clique|clica|acesse|acessa|entre|toque) (no|neste|nesse|pelo|o) link"
          r"|(link|site) abaixo", 0.2, "phishing", "pede para clicar em link"),
]

# Sinais que reduzem o risco: frases típicas de avisos legítimos.
PROTECOES: list[Regra] = [
    Regra("aviso_nao_compartilhe", r"nao (compartilhe|informe|passe|repasse)[a-z ]{0,25}(codigo|senha|token)"
          r"[a-z ]{0,15}(com ninguem|a ninguem|nem com|para ninguem)?|nunca (pedimos|solicitamos|pede|"
          r"liga pedindo)", 0.5, None, "traz o aviso 'não compartilhe seu código'"),
    Regra("canal_oficial", r"(pelo|no|so no|somente no|apenas no) (app|aplicativo|site) oficial"
          r"|(ligue|ligar) para o numero (no verso|atras) do (seu )?cartao", 0.35, None,
          "manda você usar o app oficial"),
]

_COMPILADAS = [(r, re.compile(r.padrao)) for r in REGRAS + PROTECOES]


@dataclass
class Sinal:
    regra: Regra
    inicio: int
    fim: int
    trecho: str

    @property
    def protecao(self) -> bool:
        return self.regra in PROTECOES


def encontrar(texto_normalizado: str, original: str | None = None) -> list[Sinal]:
    """Aplica as regras. Devolve um sinal por regra (a primeira ocorrência)."""
    original = original if original is not None else texto_normalizado
    sinais = []
    for regra, rx in _COMPILADAS:
        m = rx.search(texto_normalizado)
        if m:
            sinais.append(Sinal(regra, m.start(), m.end(), original[m.start():m.end()]))
    return sinais


def para_json() -> dict:
    def conv(rs: list[Regra]) -> list[dict]:
        return [{"id": r.id, "padrao": r.padrao, "peso": r.peso, "tipo": r.tipo, "explicacao": r.explicacao}
                for r in rs]
    return {"regras": conv(REGRAS), "protecoes": conv(PROTECOES), "tipos": TIPOS, "orientacoes": ORIENTACOES}
