from antigolpe.links import analisar, analisar_link, distancia, extrair


def test_distancia():
    assert distancia("nubank", "nubamk") == 1
    assert distancia("itau", "itau") == 0


def test_site_oficial_nao_gera_alerta():
    assert analisar_link("https://www.itau.com.br/cartoes") == []
    assert analisar_link("gov.br/receitafederal") == []
    assert analisar_link("rastreamento.correios.com.br") == []


def test_imitacao_de_banco():
    motivos = [a.motivo for a in analisar_link("nubamk.com.br/acesso")]
    assert any("parecido com 'nubank'" in m for m in motivos)
    motivos = [a.motivo for a in analisar_link("itau-seguranca-app.com")]
    assert any("não é o site oficial" in m for m in motivos)


def test_encurtador_ip_e_tld():
    assert analisar_link("bit.ly/abc")[0].motivo.startswith("link encurtado")
    assert analisar_link("t.co/xyz")[0].motivo.startswith("link encurtado")
    assert any("número IP" in a.motivo for a in analisar_link("187.45.12.9/login"))
    assert any(".xyz" in a.motivo for a in analisar_link("correios-rastreio.xyz"))


def test_ip_disfarcado_em_inteiro_ou_hexadecimal_tambem_e_ip():
    for link in ("http://3232235521/pix", "http://0xc0a80001/pix"):
        assert any("número IP" in a.motivo for a in analisar_link(link)), link
    assert not any("número IP" in a.motivo for a in analisar_link("http://exemplo123.com/x"))


def test_nomes_comuns_nao_viram_imitacao():
    assert not any("imitação" in a.motivo or "oficial" in a.motivo for a in analisar_link("internet.com.br"))
    assert not any("imitação" in a.motivo for a in analisar_link("minha-shop.com.br"))


def test_extrai_links_do_texto():
    assert extrair("Acesse www.exemplo.com/x agora.") == ["www.exemplo.com/x"]
    assert analisar("sem link nenhum aqui") == []
