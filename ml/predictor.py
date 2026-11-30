"""Previsão de chance de chegar à entrevista com Regressão Logística.

O modelo aprende com o PRÓPRIO histórico do usuário:
  - exemplo positivo: vaga que chegou à etapa Entrevista ou Proposta
  - exemplo negativo: vaga Encerrada sem ter passado por Entrevista
Vagas ainda em andamento não entram no treino; são elas que recebem a previsão.

Com poucos dados o modelo não é confiável, então ele só treina a partir de
MIN_EXEMPLOS vagas com desfecho e com pelo menos um exemplo de cada classe.
"""
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline

MIN_EXEMPLOS = 6
FEATURES = ["Compatibilidade", "Cobertura técnica", "Nº de requisitos", "Remoto", "Híbrido", "Presencial"]
ETAPAS_POSITIVAS = {"entrevista", "proposta"}


def _vetor(vaga):
    c = vaga.get("compat") or {}
    comp = c.get("componentes") or {}
    modelo = vaga.get("modelo") or ""
    return [
        float(c.get("score") or 0),
        float(comp.get("tecnicos", c.get("score") or 0)),
        float(len(vaga.get("tecnicos") or [])),
        1.0 if modelo == "remoto" else 0.0,
        1.0 if modelo == "híbrido" else 0.0,
        1.0 if modelo == "presencial" else 0.0,
    ]


def rotulo(vaga):
    etapas = {h.get("coluna") for h in vaga.get("historico") or []} | {vaga.get("coluna")}
    if etapas & ETAPAS_POSITIVAS:
        return 1
    if vaga.get("coluna") == "encerrada":
        return 0
    return None  # em andamento


def treinar_e_prever(vagas):
    treino = [(v, rotulo(v)) for v in vagas if rotulo(v) is not None and v.get("compat")]
    n = len(treino)
    classes = {y for _, y in treino}
    if n < MIN_EXEMPLOS or len(classes) < 2:
        faltam = max(0, MIN_EXEMPLOS - n)
        motivo = (f"Faltam {faltam} vaga(s) com desfecho e compatibilidade calculada para treinar o modelo."
                  if faltam else "O modelo precisa de vagas que chegaram à entrevista e de vagas encerradas sem entrevista.")
        return {"treinado": False, "exemplos": n, "minimo": MIN_EXEMPLOS, "motivo": motivo, "previsoes": [], "pesos": []}

    X = np.array([_vetor(v) for v, _ in treino])
    y = np.array([y for _, y in treino])
    modelo = make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=500))
    modelo.fit(X, y)
    acuracia_treino = float(modelo.score(X, y))

    coefs = modelo.named_steps["logisticregression"].coef_[0]
    pesos = sorted(({"feature": f, "peso": round(float(c), 2)} for f, c in zip(FEATURES, coefs)),
                   key=lambda d: abs(d["peso"]), reverse=True)

    previsoes = []
    for v in vagas:
        if v.get("coluna") in ("interesse", "enviada") and v.get("compat"):
            prob = float(modelo.predict_proba(np.array([_vetor(v)]))[0, 1])
            previsoes.append({"id": v["id"], "empresa": v.get("empresa"), "cargo": v.get("cargo"),
                              "probabilidade": round(prob * 100)})
    previsoes.sort(key=lambda d: d["probabilidade"], reverse=True)

    return {"treinado": True, "exemplos": n, "minimo": MIN_EXEMPLOS,
            "acuracia_treino": round(acuracia_treino * 100), "pesos": pesos, "previsoes": previsoes}
