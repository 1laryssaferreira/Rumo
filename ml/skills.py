"""Extração de habilidades com NLP baseado em dicionário.

Cada habilidade canônica tem uma lista de variações (aliases). O texto é
normalizado (minúsculas, sem acentos) e buscado com limites de palavra,
o que funciona bem em anúncios de vaga escritos em português.
"""
import re
import unicodedata

TECNICAS = {
    "Python": ["python"],
    "Flask": ["flask"],
    "Django": ["django"],
    "FastAPI": ["fastapi"],
    "JavaScript": ["javascript", "js", "ecmascript"],
    "TypeScript": ["typescript"],
    "HTML": ["html", "html5"],
    "CSS": ["css", "css3", "sass", "tailwind"],
    "React": ["react", "reactjs", "react.js"],
    "Angular": ["angular"],
    "Vue": ["vue", "vuejs", "vue.js"],
    "Node.js": ["node", "nodejs", "node.js"],
    "Express": ["express", "expressjs"],
    "Java": ["java"],
    "C#": ["c#", "csharp", ".net", "dotnet"],
    "PHP": ["php"],
    "SQL": ["sql"],
    "MySQL": ["mysql"],
    "PostgreSQL": ["postgresql", "postgres"],
    "SQLite": ["sqlite"],
    "MongoDB": ["mongodb", "mongo", "nosql"],
    "Git": ["git", "versionamento"],
    "GitHub": ["github", "gitlab"],
    "Docker": ["docker", "container", "containers"],
    "Cloud": ["cloud", "nuvem", "aws", "azure", "gcp", "google cloud"],
    "Linux": ["linux", "ubuntu", "debian"],
    "Windows": ["windows", "windows server"],
    "Redes": ["redes de computadores", "rede de computadores", "tcp/ip", "infraestrutura de rede", "redes"],
    "Suporte técnico": ["suporte tecnico", "help desk", "helpdesk", "service desk", "atendimento de chamados", "suporte n1", "suporte de ti"],
    "GLPI": ["glpi"],
    "APIs REST": ["api rest", "apis rest", "restful", "api", "apis"],
    "Testes": ["testes automatizados", "testes", "pytest", "jest", "tdd"],
    "Excel": ["excel", "planilhas"],
    "Power BI": ["power bi", "powerbi"],
    "Pandas": ["pandas"],
    "NumPy": ["numpy"],
    "scikit-learn": ["scikit-learn", "sklearn", "scikit learn"],
    "Machine Learning": ["machine learning", "aprendizado de maquina", "modelos preditivos", "ml"],
    "Inteligência Artificial": ["inteligencia artificial", "ia generativa", "ia", "ai"],
    "LLMs": ["llms", "llm", "gpt", "gemini", "chatgpt", "engenharia de prompt", "prompts", "prompt"],
    "Chatbots": ["chatbots", "chatbot", "solucoes conversacionais", "conversacional"],
    "Análise de dados": ["analise de dados", "analytics", "data analysis"],
    "Estatística": ["estatistica"],
    "Figma": ["figma"],
    "UX/UI": ["ux/ui", "experiencia do usuario", "ux", "ui"],
    "Metodologias ágeis": ["metodologias ageis", "scrum", "kanban", "agile", "ageis", "agil"],
    "Inglês": ["ingles", "english"],
}

COMPORTAMENTAIS = {
    "Comunicação": ["boa comunicacao", "comunicacao", "comunicativo", "comunicativa"],
    "Trabalho em equipe": ["trabalho em equipe", "colaboracao", "colaborativo", "colaborativa"],
    "Proatividade": ["proatividade", "proativo", "proativa"],
    "Resolução de problemas": ["resolucao de problemas", "resolver problemas", "solucao de problemas", "pensamento analitico", "raciocinio logico"],
    "Organização": ["organizacao", "organizado", "organizada", "gestao do tempo"],
    "Vontade de aprender": ["vontade de aprender", "aprendizado continuo", "curiosidade", "curioso", "curiosa"],
    "Foco no cliente": ["foco no cliente", "atendimento ao cliente", "customer experience", "empatia"],
    "Adaptabilidade": ["adaptabilidade", "flexibilidade", "flexivel"],
    "Autonomia": ["autonomia", "autonomo", "autonoma"],
}


def normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode("ascii")
    return texto.lower()


def _compilar(dic):
    padroes = {}
    for nome, aliases in dic.items():
        partes = [re.escape(normalizar(a)) for a in aliases]
        padroes[nome] = re.compile(r"(?<![\w#+])(" + "|".join(partes) + r")(?![\w#+])")
    return padroes


_TEC = _compilar(TECNICAS)
_COM = _compilar(COMPORTAMENTAIS)


def extrair(texto: str) -> dict:
    """Retorna {'tecnicos': [...], 'comportamentais': [...]} encontrados no texto."""
    t = normalizar(texto)
    return {
        "tecnicos": [n for n, p in _TEC.items() if p.search(t)],
        "comportamentais": [n for n, p in _COM.items() if p.search(t)],
    }


def canonizar(itens):
    """Mapeia itens livres (ex.: vindos da IA) para nomes canônicos quando possível."""
    saida = []
    for item in itens or []:
        achados = extrair(item)
        nomes = achados["tecnicos"] + achados["comportamentais"]
        for n in (nomes or [str(item).strip()]):
            if n and n not in saida:
                saida.append(n)
    return saida


def detectar_modelo(texto: str) -> str:
    t = normalizar(texto)
    if re.search(r"\bhibrid", t):
        return "híbrido"
    if re.search(r"\b(remoto|home ?office)\b", t):
        return "remoto"
    if re.search(r"\bpresencial\b", t):
        return "presencial"
    return "não informado"
