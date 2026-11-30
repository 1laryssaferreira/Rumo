"""Persistência em SQLite (arquivo rumo.db criado automaticamente)."""
import json
import os
import sqlite3
from contextlib import contextmanager

CAMINHO = os.getenv("RUMO_DB", os.path.join(os.path.dirname(__file__), "rumo.db"))
CAMPOS_JSON = ("tecnicos", "comportamentais", "historico", "compat")
CAMPOS_PERFIL = ("nome", "objetivo", "formacao", "experiencias", "habilidades", "projetos")

PERFIL_INICIAL = {
    "nome": "Laryssa Santos Ferreira",
    "objetivo": "Estágio em desenvolvimento, dados ou IA",
    "formacao": "Análise e Desenvolvimento de Sistemas — UniFECAF (formatura prevista para julho de 2027). "
                "Cursos de HTML, CSS e JavaScript pela Alura no ensino médio.",
    "experiencias": "Suporte de TI na UniFECAF — atendimento de chamados no GLPI, manutenção de máquinas "
                    "Ubuntu/Linux e Windows, laboratórios, impressoras e ferramentas internas",
    "habilidades": "Python, Flask, HTML, CSS, JavaScript, Node.js, Express, TypeScript, MySQL, SQLite, "
                   "Git, GitHub, GLPI, Linux, Windows, Pytest",
    "projetos": "FastBorrow — sistema web em Flask/Python para empréstimo de Chromebooks e equipamentos\n"
                "Sentinel — sistema web de segurança residencial (HTML/JS, Node/Express/TypeScript, MySQL)\n"
                "Aurora Vex — sistemas solares 3D com controle por gestos e backend Python/Flask\n"
                "Kanban Task Manager — Flask/Python com testes Pytest e CI no GitHub Actions\n"
                "Rumo — copiloto de carreira com Flask, scikit-learn e Gemini",
}


@contextmanager
def conexao():
    con = sqlite3.connect(CAMINHO)
    con.row_factory = sqlite3.Row
    try:
        yield con
        con.commit()
    finally:
        con.close()


def iniciar():
    with conexao() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS perfil (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            nome TEXT, objetivo TEXT, formacao TEXT, experiencias TEXT, habilidades TEXT, projetos TEXT
        );
        CREATE TABLE IF NOT EXISTS vagas (
            id TEXT PRIMARY KEY,
            empresa TEXT, cargo TEXT, modelo TEXT, local TEXT,
            tecnicos TEXT, comportamentais TEXT, texto TEXT,
            coluna TEXT NOT NULL DEFAULT 'interesse',
            historico TEXT, entrevista_em TEXT, notas TEXT, compat TEXT,
            criado_em TEXT DEFAULT CURRENT_TIMESTAMP
        );
        """)
        if not con.execute("SELECT 1 FROM perfil WHERE id = 1").fetchone():
            con.execute("INSERT INTO perfil (id, nome, objetivo, formacao, experiencias, habilidades, projetos) "
                        "VALUES (1, :nome, :objetivo, :formacao, :experiencias, :habilidades, :projetos)", PERFIL_INICIAL)


def _vaga(row):
    v = dict(row)
    for c in CAMPOS_JSON:
        v[c] = json.loads(v[c]) if v.get(c) else ([] if c != "compat" else None)
    return v


def obter_perfil():
    with conexao() as con:
        row = con.execute("SELECT * FROM perfil WHERE id = 1").fetchone()
    p = dict(row)
    p.pop("id", None)
    return p


def salvar_perfil(dados):
    valores = {c: str(dados.get(c) or "") for c in CAMPOS_PERFIL}
    with conexao() as con:
        con.execute("UPDATE perfil SET nome=:nome, objetivo=:objetivo, formacao=:formacao, experiencias=:experiencias, "
                    "habilidades=:habilidades, projetos=:projetos WHERE id = 1", valores)
    return obter_perfil()


def listar_vagas():
    with conexao() as con:
        return [_vaga(r) for r in con.execute("SELECT * FROM vagas ORDER BY criado_em")]


def obter_vaga(vid):
    with conexao() as con:
        row = con.execute("SELECT * FROM vagas WHERE id = ?", (vid,)).fetchone()
    return _vaga(row) if row else None


def salvar_vaga(v):
    dados = {k: v.get(k) for k in ("id", "empresa", "cargo", "modelo", "local", "texto", "coluna", "entrevista_em", "notas")}
    for c in CAMPOS_JSON:
        dados[c] = json.dumps(v.get(c), ensure_ascii=False) if v.get(c) is not None else None
    with conexao() as con:
        con.execute("""
        INSERT INTO vagas (id, empresa, cargo, modelo, local, tecnicos, comportamentais, texto, coluna,
                           historico, entrevista_em, notas, compat)
        VALUES (:id, :empresa, :cargo, :modelo, :local, :tecnicos, :comportamentais, :texto, :coluna,
                :historico, :entrevista_em, :notas, :compat)
        ON CONFLICT(id) DO UPDATE SET empresa=excluded.empresa, cargo=excluded.cargo, modelo=excluded.modelo,
            local=excluded.local, tecnicos=excluded.tecnicos, comportamentais=excluded.comportamentais,
            texto=excluded.texto, coluna=excluded.coluna, historico=excluded.historico,
            entrevista_em=excluded.entrevista_em, notas=excluded.notas, compat=excluded.compat
        """, dados)
    return obter_vaga(v["id"])


def excluir_vaga(vid):
    with conexao() as con:
        con.execute("DELETE FROM vagas WHERE id = ?", (vid,))
