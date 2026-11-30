"""Compatibilidade perfil × vaga.

O score combina três sinais:
  1. Cobertura dos requisitos técnicos (peso 60%)
  2. Cobertura dos requisitos comportamentais (peso 15%)
  3. Similaridade textual TF-IDF + cosseno entre o perfil e o anúncio (peso 25%)

A similaridade TF-IDF captura proximidade de vocabulário mesmo quando o
requisito não está no dicionário de habilidades (ex.: "chamados", "laboratório").
"""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .skills import extrair, normalizar

PESOS = {"tecnicos": 0.60, "comportamentais": 0.15, "texto": 0.25}

# palavras muito comuns em anúncios que não ajudam a comparar
STOPWORDS_PT = """a o e de da do das dos em para por com sem um uma uns umas no na nos nas
ao aos à às que se ou como mais muito ser ter estar sua seu suas seus voce voces nosso
nossa nossos nossas vaga vagas empresa oportunidade buscamos procuramos requisitos
desejavel desejaveis diferencial diferenciais experiencia conhecimento conhecimentos
atividades responsabilidades beneficios area time equipe trabalho cursando superior
completo incompleto nivel sera sobre entre ate pelo pela pelos pelas este esta isso""".split()


def texto_perfil(perfil: dict) -> str:
    campos = ["objetivo", "formacao", "experiencias", "habilidades", "projetos"]
    return " \n".join(str(perfil.get(c) or "") for c in campos)


def texto_vaga(vaga: dict) -> str:
    partes = [vaga.get("cargo") or "", " ".join(vaga.get("tecnicos") or []),
              " ".join(vaga.get("comportamentais") or []), vaga.get("texto") or ""]
    return " \n".join(partes)


def similaridade_texto(perfil_txt: str, vaga_txt: str, corpus_extra=None):
    """Retorna (cosseno 0..1, termos em comum mais relevantes)."""
    docs = [normalizar(perfil_txt), normalizar(vaga_txt)] + [normalizar(t) for t in (corpus_extra or [])]
    if not docs[0].strip() or not docs[1].strip():
        return 0.0, []
    vec = TfidfVectorizer(stop_words=STOPWORDS_PT, ngram_range=(1, 2), min_df=1, sublinear_tf=True)
    try:
        m = vec.fit_transform(docs)
    except ValueError:  # vocabulário vazio
        return 0.0, []
    cos = float(cosine_similarity(m[0], m[1])[0, 0])
    produto = m[0].multiply(m[1]).toarray()[0]
    nomes = vec.get_feature_names_out()
    top = [nomes[i] for i in produto.argsort()[::-1][:8] if produto[i] > 0]
    return cos, top


def _cobertura(requisitos, perfil_txt):
    """Separa requisitos que aparecem no perfil (por habilidade canônica ou texto)."""
    achados = extrair(perfil_txt)
    tem_canon = set(achados["tecnicos"] + achados["comportamentais"])
    perfil_norm = normalizar(perfil_txt)
    tem, falta = [], []
    for r in requisitos or []:
        canon = extrair(r)
        nomes = set(canon["tecnicos"] + canon["comportamentais"])
        if (nomes and nomes & tem_canon) or normalizar(r) in perfil_norm:
            tem.append(r)
        else:
            falta.append(r)
    total = len(requisitos or [])
    return tem, falta, (len(tem) / total if total else None)


def calcular(perfil: dict, vaga: dict, corpus_extra=None) -> dict:
    p_txt = texto_perfil(perfil)
    tem_t, falta_t, cob_t = _cobertura(vaga.get("tecnicos"), p_txt)
    tem_c, falta_c, cob_c = _cobertura(vaga.get("comportamentais"), p_txt)
    cos, termos = similaridade_texto(p_txt, texto_vaga(vaga), corpus_extra)
    # cossenos entre textos curtos e longos ficam baixos; 0.35 já indica boa proximidade
    sim = min(1.0, cos / 0.35)

    componentes, peso_total, soma = {}, 0.0, 0.0
    for nome, valor in (("tecnicos", cob_t), ("comportamentais", cob_c), ("texto", sim)):
        if valor is None:
            continue
        componentes[nome] = round(valor * 100)
        soma += PESOS[nome] * valor
        peso_total += PESOS[nome]
    score = round(100 * soma / peso_total) if peso_total else 0

    return {
        "score": score,
        "componentes": componentes,
        "tem": tem_t + tem_c,
        "falta": falta_t + falta_c,
        "termos_em_comum": termos,
        "cosseno": round(cos, 3),
    }
