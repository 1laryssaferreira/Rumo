"""Rumo — copiloto de carreira para estudantes de tecnologia.

Backend Flask com:
  - NLP por dicionário para extrair habilidades das vagas (ml/skills.py)
  - Compatibilidade com TF-IDF + similaridade do cosseno (ml/matcher.py)
  - Regressão Logística treinada no histórico do usuário (ml/predictor.py)
  - IA generativa (Gemini) para extração, sugestões e entrevista (ai/llm.py),
    com modo offline quando não há chave de API (ai/offline.py)
"""
import os
import uuid
from collections import Counter
from datetime import datetime

from flask import Flask, jsonify, render_template, request

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

import database as db
from ai import llm, offline
from ml import matcher, predictor
from ml.skills import canonizar, extrair, normalizar

app = Flask(__name__)
db.iniciar()

COLUNAS = ["interesse", "enviada", "entrevista", "proposta", "encerrada"]
MODELOS = {"presencial", "híbrido", "remoto", "não informado"}


def agora():
    return datetime.now().isoformat(timespec="seconds")


def erro(msg, status=400):
    return jsonify({"erro": msg}), status


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/estado")
def estado():
    return jsonify({"perfil": db.obter_perfil(), "vagas": db.listar_vagas(), "ia_online": llm.disponivel()})


@app.put("/api/perfil")
def salvar_perfil():
    return jsonify(db.salvar_perfil(request.get_json(force=True) or {}))


@app.post("/api/vagas/analisar")
def analisar_vaga():
    texto = (request.get_json(force=True) or {}).get("texto", "").strip()
    if len(texto) < 40:
        return erro("Cole o anúncio completo — o texto está curto demais para analisar.")
    fonte = "ia"
    try:
        dados = llm.extrair_vaga(texto)
    except llm.LLMIndisponivel:
        dados, fonte = offline.extrair_vaga(texto), "offline"
    # o dicionário de habilidades complementa o que a IA extraiu e padroniza os nomes
    hab = extrair(texto)
    dados["tecnicos"] = canonizar(list(dados.get("tecnicos") or []) + hab["tecnicos"])
    dados["comportamentais"] = canonizar(list(dados.get("comportamentais") or []) + hab["comportamentais"])
    if dados.get("modelo") not in MODELOS:
        dados["modelo"] = "não informado"
    dados["fonte"] = fonte
    return jsonify(dados)


@app.post("/api/vagas")
def criar_vaga():
    d = request.get_json(force=True) or {}
    if not (d.get("empresa") or d.get("cargo")):
        return erro("Preencha pelo menos a empresa ou o cargo.")
    vaga = {
        "id": uuid.uuid4().hex[:10],
        "empresa": d.get("empresa", "").strip(), "cargo": d.get("cargo", "").strip(),
        "modelo": d.get("modelo") if d.get("modelo") in MODELOS else "não informado",
        "local": d.get("local", "").strip(),
        "tecnicos": d.get("tecnicos") or [], "comportamentais": d.get("comportamentais") or [],
        "texto": (d.get("texto") or "")[:20000],
        "coluna": "interesse", "historico": [{"coluna": "interesse", "data": agora()}],
        "entrevista_em": "", "notas": "", "compat": None,
    }
    return jsonify(db.salvar_vaga(vaga)), 201


@app.patch("/api/vagas/<vid>")
def atualizar_vaga(vid):
    vaga = db.obter_vaga(vid)
    if not vaga:
        return erro("Vaga não encontrada.", 404)
    d = request.get_json(force=True) or {}
    if "coluna" in d and d["coluna"] in COLUNAS and d["coluna"] != vaga["coluna"]:
        vaga["coluna"] = d["coluna"]
        vaga["historico"].append({"coluna": d["coluna"], "data": agora()})
    for campo in ("entrevista_em", "notas"):
        if campo in d:
            vaga[campo] = str(d[campo] or "")
    return jsonify(db.salvar_vaga(vaga))


@app.delete("/api/vagas/<vid>")
def excluir_vaga(vid):
    db.excluir_vaga(vid)
    return "", 204


@app.post("/api/vagas/<vid>/compatibilidade")
def compatibilidade(vid):
    vaga = db.obter_vaga(vid)
    if not vaga:
        return erro("Vaga não encontrada.", 404)
    perfil = db.obter_perfil()
    corpus = [matcher.texto_vaga(v) for v in db.listar_vagas() if v["id"] != vid]
    compat = matcher.calcular(perfil, vaga, corpus_extra=corpus)
    compat["sugestoes"], compat["dica"], compat["plano_estudo"] = [], "", []
    try:
        extra = llm.sugestoes(perfil, vaga, compat)
        compat["sugestoes"] = (extra.get("sugestoes") or [])[:3]
        compat["dica"] = extra.get("dica") or ""
        compat["plano_estudo"] = (extra.get("plano_estudo") or [])[:3]
    except llm.LLMIndisponivel:
        if compat["falta"]:
            compat["dica"] = f"Priorize estudar {compat['falta'][0]} e cite projetos onde já usou o que a vaga pede."
    vaga["compat"] = compat
    return jsonify(db.salvar_vaga(vaga))


@app.post("/api/entrevista")
def entrevista():
    d = request.get_json(force=True) or {}
    vaga = db.obter_vaga(d.get("vaga_id", ""))
    if not vaga:
        return erro("Escolha uma vaga.", 404)
    turnos = [t for t in (d.get("turnos") or []) if t.get("role") in ("user", "assistant") and t.get("content")]
    perfil = db.obter_perfil()
    try:
        texto, fonte = llm.entrevista(vaga, perfil, turnos), "ia"
    except llm.LLMIndisponivel:
        texto, fonte = offline.entrevista(vaga, perfil, turnos), "offline"
    return jsonify({"texto": texto, "fonte": fonte})


@app.get("/api/painel")
def painel():
    vagas = db.listar_vagas()
    perfil = db.obter_perfil()
    enviadas = [v for v in vagas if any(h["coluna"] != "interesse" for h in v["historico"])]
    chegaram = [v for v in vagas if predictor.rotulo(v) == 1]
    scores = [v["compat"]["score"] for v in vagas if v.get("compat")]

    minhas = set(extrair(matcher.texto_perfil(perfil))["tecnicos"])
    minhas_norm = normalizar(perfil.get("habilidades", ""))
    contagem = Counter(t for v in vagas for t in v["tecnicos"])
    habilidades = [{"nome": n, "vagas": c, "tenho": n in minhas or normalizar(n) in minhas_norm}
                   for n, c in contagem.most_common(10)]
    estudar = next((h for h in habilidades if not h["tenho"]), None)

    return jsonify({
        "total": len(vagas),
        "enviadas": len(enviadas),
        "taxa_entrevista": round(100 * len(chegaram) / len(enviadas)) if enviadas else 0,
        "compat_media": round(sum(scores) / len(scores)) if scores else None,
        "habilidades": habilidades,
        "estudar": estudar,
        "modelo": predictor.treinar_e_prever(vagas),
    })


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=os.getenv("FLASK_DEBUG") == "1")
