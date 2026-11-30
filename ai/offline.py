"""Modo offline: o app continua funcionando sem chave de API.

- Extração de vaga: dicionário de habilidades + heurísticas de texto.
- Entrevista: banco de perguntas gerado a partir dos requisitos e feedback
  por regras (tamanho da resposta, uso de exemplos e estrutura STAR).
"""
import re

from ml.skills import extrair, detectar_modelo, normalizar


def extrair_vaga(texto: str) -> dict:
    linhas = [l.strip(" -•\t") for l in texto.splitlines() if l.strip()]
    cargo = linhas[0][:90] if linhas else ""
    empresa = ""
    m = (re.search(r"empresa\s*:\s*([^\n,.;|]{2,50})", texto, re.I)
         or re.search(r"\s[-|–]\s*([A-Z][\w&.\- ]{1,40})$", linhas[0] if linhas else "")
         or re.search(r"\b(?:na|no)\s+([A-Z][\w&\-]+(?:\s[A-Z][\w&\-]+)*)", texto))
    if m:
        empresa = m.group(1).strip()
        cargo = re.sub(r"\s*[-|–]\s*" + re.escape(empresa) + r"\s*$", "", cargo)
    local = ""
    m = re.search(r"\b(S[aã]o Paulo|Rio de Janeiro|Belo Horizonte|Curitiba|Campinas|Barueri|Osasco|Tabo[aã]o da Serra)\b", texto, re.I)
    if m:
        local = m.group(1)
    hab = extrair(texto)
    return {"empresa": empresa, "cargo": cargo, "modelo": detectar_modelo(texto), "local": local,
            "tecnicos": hab["tecnicos"], "comportamentais": hab["comportamentais"]}


COMPORTAMENTAIS = [
    "Conte sobre uma situação em que você teve que resolver um problema com pouco tempo. O que você fez?",
    "Fale de um momento em que trabalhou em equipe e houve uma discordância. Como lidou com isso?",
    "Qual foi a coisa mais difícil que você aprendeu sozinha(o) e como foi esse processo?",
    "Por que você quer trabalhar nesta empresa e nesta vaga?",
    "Conte sobre um erro que você cometeu e o que aprendeu com ele.",
]


def _perguntas(vaga):
    tec = [f"Me conte sobre um projeto ou situação real em que você usou {t}. Qual foi o seu papel?"
           for t in (vaga.get("tecnicos") or [])[:5]]
    if not tec:
        tec = ["Qual projeto você mais se orgulha de ter feito e quais tecnologias usou?"]
    perguntas = []
    for i in range(max(len(tec), len(COMPORTAMENTAIS))):
        if i < len(tec):
            perguntas.append(tec[i])
        if i < len(COMPORTAMENTAIS):
            perguntas.append(COMPORTAMENTAIS[i])
    return perguntas


def _feedback(resposta: str) -> str:
    r = normalizar(resposta)
    palavras = len(r.split())
    fortes, melhorar = [], []
    if palavras >= 60:
        fortes.append("resposta completa e desenvolvida")
    elif palavras < 25:
        melhorar.append("desenvolva mais: tente responder em 4 a 6 frases")
    if re.search(r"\b(projeto|quando|uma vez|no estagio|na faculdade|por exemplo)\b", r):
        fortes.append("trouxe um exemplo concreto")
    else:
        melhorar.append("inclua um exemplo real de projeto, estágio ou faculdade")
    if re.search(r"\b(resultado|consegui|reduziu|melhorou|aprendi|entreguei)\b", r):
        fortes.append("mostrou o resultado ou aprendizado")
    else:
        melhorar.append("termine contando o resultado (método STAR: situação, tarefa, ação, resultado)")
    if re.search(r"\b(eu fiz|eu criei|eu desenvolvi|eu resolvi|eu configurei|implementei|desenvolvi|criei)\b", r):
        fortes.append("deixou claro o que você fez")
    if not fortes:
        fortes.append("você respondeu de forma direta")
    return ("Pontos fortes: " + "; ".join(fortes) + ".\n"
            "O que melhorar: " + ("; ".join(melhorar) if melhorar else "continue assim, está ótima") + ".")


def entrevista(vaga: dict, perfil: dict, turnos: list) -> str:
    perguntas = _perguntas(vaga)
    respondidas = sum(1 for t in turnos if t["role"] == "user")
    if respondidas == 0:
        return (f"Olá! Sou a recrutadora da {vaga.get('empresa') or 'empresa'} e vou conduzir sua entrevista "
                f"para {vaga.get('cargo') or 'a vaga'}.\n\nPrimeira pergunta: {perguntas[0]}")
    ultima = turnos[-1]["content"]
    if "encerrar" in normalizar(ultima) or respondidas >= len(perguntas):
        return _feedback(ultima) + "\n\nObrigada! Encerramos a simulação. Revise os pontos de melhoria e tente de novo."
    return _feedback(ultima) + f"\n\nPróxima pergunta: {perguntas[respondidas]}"
