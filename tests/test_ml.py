import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from ml import matcher, predictor
from ml.skills import extrair, detectar_modelo, canonizar
from ai import offline

VAGA_TXT = """Estágio em Desenvolvimento Python - Empresa Acme
Modelo híbrido em São Paulo. Requisitos: cursando ADS, Python, Flask, SQL e Git.
Diferencial: Docker e inglês. Buscamos boa comunicação e trabalho em equipe."""

PERFIL = {"formacao": "ADS", "habilidades": "Python, Flask, MySQL, Git, HTML",
          "experiencias": "Suporte de TI com GLPI", "projetos": "FastBorrow em Flask"}


def test_extrai_habilidades():
    h = extrair(VAGA_TXT)
    for s in ["Python", "Flask", "SQL", "Git", "Docker", "Inglês"]:
        assert s in h["tecnicos"]
    assert "Comunicação" in h["comportamentais"]
    assert "Trabalho em equipe" in h["comportamentais"]


def test_nao_confunde_java_com_javascript():
    assert "Java" not in extrair("Experiência com JavaScript")["tecnicos"]


def test_modelo_trabalho():
    assert detectar_modelo(VAGA_TXT) == "híbrido"
    assert detectar_modelo("vaga 100% home office") == "remoto"


def test_canonizar():
    assert canonizar(["python 3", "Node"]) == ["Python", "Node.js"]


def test_score_maior_para_vaga_compativel():
    boa = {"cargo": "Estágio Python", "tecnicos": ["Python", "Flask", "Git"], "comportamentais": [], "texto": VAGA_TXT}
    ruim = {"cargo": "Estágio Java", "tecnicos": ["Java", "Spring", "Kotlin"], "comportamentais": [], "texto": "Java Spring Kotlin microsserviços"}
    a, b = matcher.calcular(PERFIL, boa), matcher.calcular(PERFIL, ruim)
    assert a["score"] > b["score"]
    assert "Python" in a["tem"] and "Java" in b["falta"]
    assert 0 <= a["score"] <= 100


def _vaga(i, score, coluna, hist):
    return {"id": str(i), "empresa": f"E{i}", "cargo": "c", "modelo": "remoto", "tecnicos": ["a"] * 3,
            "coluna": coluna, "historico": [{"coluna": h} for h in hist],
            "compat": {"score": score, "componentes": {"tecnicos": score}}}


def test_predictor_precisa_de_dados():
    r = predictor.treinar_e_prever([_vaga(1, 80, "entrevista", ["entrevista"])])
    assert r["treinado"] is False


def test_predictor_aprende():
    vagas = [_vaga(i, 80 + i, "entrevista", ["enviada", "entrevista"]) for i in range(4)]
    vagas += [_vaga(10 + i, 20 + i, "encerrada", ["enviada", "encerrada"]) for i in range(4)]
    vagas += [_vaga(90, 85, "enviada", ["enviada"]), _vaga(91, 15, "enviada", ["enviada"])]
    r = predictor.treinar_e_prever(vagas)
    assert r["treinado"]
    probs = {p["id"]: p["probabilidade"] for p in r["previsoes"]}
    assert probs["90"] > probs["91"]


def test_entrevista_offline():
    vaga = {"empresa": "Acme", "cargo": "Estágio", "tecnicos": ["Python"]}
    t1 = offline.entrevista(vaga, PERFIL, [])
    assert "Primeira pergunta" in t1
    t2 = offline.entrevista(vaga, PERFIL, [{"role": "assistant", "content": t1}, {"role": "user", "content": "Fiz um projeto"}])
    assert "O que melhorar" in t2 and "Próxima pergunta" in t2
