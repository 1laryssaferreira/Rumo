"""Integração com o Gemini (Google AI Studio) via API REST.

Se GEMINI_API_KEY não estiver configurada ou a chamada falhar, as funções
levantam LLMIndisponivel e o app usa os modos offline (ver ai/offline.py).
"""
import json
import os
import re

import requests

URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


class LLMIndisponivel(Exception):
    pass


def disponivel() -> bool:
    return bool(os.getenv("GEMINI_API_KEY"))


def _chamar(conteudos, sistema=None, json_mode=False, temperatura=0.4, timeout=60):
    chave = os.getenv("GEMINI_API_KEY")
    if not chave:
        raise LLMIndisponivel("GEMINI_API_KEY não configurada")
    modelo = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    corpo = {
        "contents": conteudos,
        "generationConfig": {"temperature": temperatura},
    }
    if sistema:
        corpo["systemInstruction"] = {"parts": [{"text": sistema}]}
    if json_mode:
        corpo["generationConfig"]["responseMimeType"] = "application/json"
    try:
        r = requests.post(URL.format(model=modelo), params={"key": chave}, json=corpo, timeout=timeout)
        r.raise_for_status()
        dados = r.json()
        return "".join(p.get("text", "") for p in dados["candidates"][0]["content"]["parts"])
    except (requests.RequestException, KeyError, IndexError, ValueError) as e:
        raise LLMIndisponivel(str(e)) from e


def _json(texto):
    limpo = re.sub(r"^```(?:json)?|```$", "", texto.strip(), flags=re.M).strip()
    try:
        return json.loads(limpo)
    except json.JSONDecodeError as e:
        raise LLMIndisponivel("Resposta da IA não veio em JSON") from e


def extrair_vaga(texto: str) -> dict:
    prompt = f"""Extraia as informações do anúncio de vaga abaixo e responda SOMENTE com JSON:
{{"empresa":"", "cargo":"", "modelo":"presencial|híbrido|remoto|não informado", "local":"",
 "tecnicos":["..."], "comportamentais":["..."]}}
Regras: requisitos curtos (1 a 4 palavras), em português. "tecnicos" = ferramentas, linguagens,
conhecimentos e formação; "comportamentais" = habilidades interpessoais. Se algo não aparecer,
use "não informado" ou lista vazia. Não invente.

ANÚNCIO:
{texto[:20000]}"""
    return _json(_chamar([{"role": "user", "parts": [{"text": prompt}]}], json_mode=True, temperatura=0.1))


def sugestoes(perfil: dict, vaga: dict, compat: dict) -> dict:
    prompt = f"""Você é orientador(a) de carreira para estudantes de tecnologia.
Um modelo de machine learning já calculou a compatibilidade: {compat['score']}%.
O que a pessoa tem: {', '.join(compat['tem']) or 'nada identificado'}.
O que falta: {', '.join(compat['falta']) or 'nada'}.

Responda SOMENTE com JSON:
{{"sugestoes":[{{"experiencia":"nome curto","texto":"1-2 frases"}}], "dica":"uma frase prática",
 "plano_estudo":["passo curto", "..."]}}
Regras:
- "sugestoes": até 3, reescrevendo SOMENTE experiências e projetos que existem no perfil, destacando
  o que a vaga pede. Nunca invente ferramentas, números ou resultados.
- "plano_estudo": até 3 passos concretos para cobrir o que falta.
- Português do Brasil.

VAGA: {vaga.get('cargo')} na {vaga.get('empresa')}
Requisitos: {', '.join((vaga.get('tecnicos') or []) + (vaga.get('comportamentais') or []))}

PERFIL:
Formação: {perfil.get('formacao')}
Experiências: {perfil.get('experiencias')}
Habilidades: {perfil.get('habilidades')}
Projetos: {perfil.get('projetos')}"""
    return _json(_chamar([{"role": "user", "parts": [{"text": prompt}]}], json_mode=True))


def entrevista(vaga: dict, perfil: dict, turnos: list) -> str:
    sistema = f"""Você é recrutador(a) conduzindo uma entrevista simulada para a vaga de {vaga.get('cargo')}
na {vaga.get('empresa')}. Requisitos técnicos: {', '.join(vaga.get('tecnicos') or [])}.
Requisitos comportamentais: {', '.join(vaga.get('comportamentais') or [])}.
Perfil do(a) candidato(a): Formação: {perfil.get('formacao')}. Experiências: {perfil.get('experiencias')}.
Habilidades: {perfil.get('habilidades')}. Projetos: {perfil.get('projetos')}.
Regras:
- UMA pergunta por vez, alternando técnicas e comportamentais. Nunca repita perguntas.
- Depois de cada resposta, dê feedback curto e honesto em dois blocos: "Pontos fortes:" e
  "O que melhorar:", e então "Próxima pergunta:" com a nova pergunta.
- Se pedirem para encerrar, faça um resumo com 3 pontos fortes e 3 pontos para treinar.
- Português do Brasil, tom acolhedor e profissional, sem markdown."""
    conteudos = [{"role": "user", "parts": [{"text": "Comece a entrevista: apresente-se em uma frase e faça a primeira pergunta."}]}]
    for t in turnos:
        conteudos.append({"role": "model" if t["role"] == "assistant" else "user", "parts": [{"text": t["content"]}]})
    return _chamar(conteudos, sistema=sistema, temperatura=0.7)
