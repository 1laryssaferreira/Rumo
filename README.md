# 🧭 Rumo — copiloto de carreira com IA e Machine Learning

Aplicação web que ajuda estudantes de tecnologia a organizar candidaturas, medir a compatibilidade com cada vaga e treinar para entrevistas.

Desenvolvido por **Laryssa Santos Ferreira** — Análise e Desenvolvimento de Sistemas, UniFECAF.

## Funcionalidades

- **Análise de vagas:** cole o anúncio e o sistema extrai empresa, cargo, modelo de trabalho e requisitos.
- **Kanban de candidaturas:** Interesse → Enviada → Entrevista → Proposta → Encerrada, com histórico de datas.
- **Compatibilidade perfil × vaga:** score de 0 a 100% explicado por componentes, com o que você tem, o que falta e termos em comum.
- **Sugestões da IA:** como descrever suas experiências para cada vaga (sem inventar nada) e plano de estudo.
- **Simulador de entrevista:** uma pergunta por vez, com feedback de pontos fortes e pontos de melhoria.
- **Painel:** taxa de chegada à entrevista, habilidades mais pedidas, próxima habilidade para estudar e lembretes.
- **Previsão de chance de entrevista:** modelo que aprende com o seu próprio histórico.

## IA e Machine Learning aplicados

| Técnica | Onde | Para quê |
|---|---|---|
| NLP por dicionário + expressões regulares | `ml/skills.py` | Extrair e padronizar ~55 habilidades técnicas e comportamentais |
| TF-IDF + similaridade do cosseno (scikit-learn) | `ml/matcher.py` | Medir proximidade de vocabulário entre perfil e vaga |
| Score híbrido ponderado | `ml/matcher.py` | 60% requisitos técnicos, 15% comportamentais, 25% similaridade textual |
| Regressão Logística (scikit-learn) | `ml/predictor.py` | Prever a chance de uma vaga chegar à entrevista, treinada no histórico do usuário |
| LLM (Google Gemini) | `ai/llm.py` | Extração de vagas, sugestões personalizadas e entrevista simulada |

O app funciona **sem chave de API** (modo offline): a extração usa o dicionário de habilidades e a entrevista usa um banco de perguntas com feedback por regras (método STAR). Com a chave do Gemini, essas partes ficam mais inteligentes.

A Regressão Logística só é treinada a partir de 6 vagas com desfecho (que chegaram à entrevista ou foram encerradas), com exemplos dos dois tipos, para evitar conclusões com pouquíssimos dados.

## Tecnologias

Python · Flask · SQLite · scikit-learn · NumPy · Google Gemini API · HTML · CSS · JavaScript · Pytest

## Como rodar

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env            # opcional: coloque sua GEMINI_API_KEY
python app.py
```

Acesse http://localhost:5000. A chave gratuita do Gemini é gerada em https://aistudio.google.com/apikey.

## Testes

```bash
python -m pytest
```

## Estrutura

```
rumo/
├── app.py              # rotas Flask e API REST
├── database.py         # SQLite
├── ml/
│   ├── skills.py       # extração de habilidades (NLP)
│   ├── matcher.py      # TF-IDF + score de compatibilidade
│   └── predictor.py    # Regressão Logística
├── ai/
│   ├── llm.py          # integração com Gemini
│   └── offline.py      # modo sem API
├── templates/index.html
├── static/             # CSS e JavaScript
└── tests/test_ml.py
```

## API

| Método | Rota | Descrição |
|---|---|---|
| GET | `/api/estado` | Perfil, vagas e status da IA |
| PUT | `/api/perfil` | Atualiza o perfil |
| POST | `/api/vagas/analisar` | Extrai dados de um anúncio |
| POST | `/api/vagas` | Cria vaga |
| PATCH | `/api/vagas/<id>` | Muda etapa, data da entrevista ou anotações |
| DELETE | `/api/vagas/<id>` | Exclui vaga |
| POST | `/api/vagas/<id>/compatibilidade` | Calcula compatibilidade (ML + IA) |
| POST | `/api/entrevista` | Próxima mensagem da entrevista simulada |
| GET | `/api/painel` | Estatísticas e previsões do modelo |
