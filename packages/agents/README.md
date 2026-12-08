# Agentes

Biblioteca Python para os agentes do RatatouilleAI (Guardião/NutriGuard, Planejador/Chef
Regional). API e worker importarão esta biblioteca. Workflows coordenam ferramentas, contexto
e respostas estruturadas. Restrições obrigatórias são aplicadas em código no pacote
recommendation; um parecer do LLM não substitui essa validação.

Status: **a Nutripédia (RAG sobre a bibliografia) está implementada** em
`src/ratatouille_agents/tools/nutripedia`, com testes e avaliação. O núcleo inicial do
Guardião consulta a Nutripédia no protótipo local e devolve respostas e fontes. O protótipo
também pode pedir ao GPT-6 Luna uma sugestão estruturada e rastreável, sempre não aprovada e
sem efeito sobre a decisão de atendimento. O adaptador HTTP Guardião → Planejador está disponível em `apps/ai-api` e bloqueia políticas
pendentes, não aprovadas ou sem IDs verificáveis. O runtime lê apenas os campos de aprovação
manual da matriz; atualmente não há políticas aprovadas. Essa integração entre pacotes Python
não conecta o web-app. A visão do Guardião está documentada em
[`docs/guardiao.md`](docs/guardiao.md); os protótipos em HTML e Python ficam em
[`prototipos/guardiao`](prototipos/guardiao/README.md).
As expectativas de avaliação manual do Luna e a planilha versionada ficam em
[`evals/guardiao`](evals/guardiao/).

## Nutripédia

Busca trechos dos PDFs da bibliografia de nutrição e pede ao Gemini uma resposta que use
**apenas** esses trechos, citando a fonte (`[1]`, `[2]`...). Quando a bibliografia não cobre o
assunto, o modelo recusa responder. A saída traz o texto, o modelo usado e as fontes
(arquivo, página e similaridade com a pergunta).

1. Os PDFs são divididos em trechos de 500 caracteres, com 100 de sobreposição. As
   [fichas](data/nutripedia/fichas/README.md) do grupo, em Markdown, viram um trecho por seção.
2. Os embeddings vêm de `paraphrase-multilingual-MiniLM-L12-v2` e ficam salvos em disco.
3. A busca é **híbrida**: vetorial + palavra-chave (BM25), combinadas por _Reciprocal Rank
   Fusion_. Os 5 melhores trechos vão para o modelo.
4. O Gemini responde, tentando `gemini-3.5-flash`, `gemini-3.5-flash-lite` e
   `gemini-3.1-flash-lite`, nessa ordem.

É a base de conhecimento prevista para o Guardião consultar doenças e alergias. Hoje a
resposta é texto livre: para o Guardião usá-la, falta uma saída estruturada (o que excluir,
o que limitar, fontes) e a lista de restrições críticas tratada em código.

### Instalar

Requer Python 3.11+. Na pasta `packages/agents`:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[rag,dev]"
```

O extra `rag` instala o PyTorch (via sentence-transformers) e é pesado. Os testes unitários
precisam só de `.[dev]`. Ainda não há lockfile do uv (ver `docs/architecture.md`).

### Configurar

1. Copie os PDFs da pasta do Drive do grupo para `data/nutripedia/pdfs/` (veja
   [a lista](data/nutripedia/README.md)). Eles não vão para o Git.
2. Coloque as chaves `GEMINI_API_KEY` e `OPENAI_API_KEY` em `infra/.env` (o exemplo está em
   `infra/.env.example`). Variáveis de ambiente do processo têm prioridade.

Na primeira execução o índice é criado em `data/nutripedia/indice/` (cerca de 2 minutos).
Ele é recriado sozinho quando entra ou sai um PDF ou quando uma ficha muda; ao trocar o
conteúdo de um PDF mantendo o nome, apague essa pasta.

### Usar

```powershell
.venv\Scripts\nutripedia.exe                           # conversa no terminal
.venv\Scripts\nutripedia.exe "A aveia contém glúten?"  # uma pergunta
```

```python
from ratatouille_agents.tools.nutripedia import GeradorGemini, criar_nutripedia, responder
from ratatouille_agents.tools.nutripedia.config import obter_chave_gemini

nutripedia = criar_nutripedia()
resposta = responder(nutripedia, GeradorGemini(obter_chave_gemini()), "A aveia contém glúten?")
print(resposta.texto, resposta.recusou, [f.trecho.arquivo for f in resposta.fontes])
```

A pergunta e os trechos vão para o Google; depois, a resposta e os mesmos trechos podem ser
enviados à OpenAI para a sugestão. Não coloque dados pessoais na pergunta.

### Testar e avaliar

```powershell
.venv\Scripts\python.exe -m pytest                                # unitários, sem rede
.venv\Scripts\python.exe evals\nutripedia\avaliar.py --so-busca   # acerto da busca, sem Gemini
.venv\Scripts\python.exe evals\nutripedia\avaliar.py              # avaliação completa
```

A avaliação usa as 36 perguntas de `evals/nutripedia/perguntas.json` (30 cobertas pela
bibliografia e 6 de fora) e gera relatório HTML, CSV e JSON em `evals/nutripedia/resultados/`.
Resultado da última execução completa, antes das fichas e do PDF da Anvisa:

| Verificação                            | Vetorial | Híbrida  |
| -------------------------------------- | -------- | -------- |
| Busca acerta o trecho (top 5)          | 77%      | **83%**  |
| Perguntas cobertas respondidas         | 23 de 30 | 26 de 30 |
| Respostas fiéis aos trechos (juiz LLM) | 22       | 23       |
| Perguntas de fora recusadas            | 6 de 6   | 6 de 6   |

Com as 50 fichas e os PDFs oficiais das fontes (dos documentos longos, só as páginas sobre
alimentação), a busca híbrida acerta 53% no top 5 (vetorial 73%). A maior parte dos erros
restantes é legítima: a resposta vem de uma ficha ou de um PDF novo do mesmo assunto, ou do
PDF certo num trecho sem o termo esperado, e a avaliação só aceita o arquivo e o termo
originais. Nas 100 perguntas de teste das fichas, a ficha certa vem entre os 5 primeiros
trechos em 93%.

Limitações conhecidas: o PDF de alimentos funcionais é escaneado e fica fora do índice; o
início de um trecho pode cair no meio de uma palavra (o fim nunca); e a bibliografia não cobre
suplementos, vitamina D nem fatores de risco do diabetes tipo 2.
