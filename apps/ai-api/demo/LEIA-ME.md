# Bancada de testes do RatatouilleIA (Streamlit)

Uma página para testar o caminho inteiro, do cadastro ao prato, vendo o que cada parte faz:

```
cadastro ─► Guardião ─► adaptador ─► Planejador ─► opções do dia ─► conversa com a LLM do Montador
            (matriz,     (entrada     (Montador,
             fichas,      do           Avaliador,
             RAG)         Planejador)  SOM)
```

A página não decide nada. Ela só chama a API de IA e o servidor da LLM do Montador e mostra o que
cada etapa devolveu, para você conferir.

## As três peças

| Peça | Endereço | O que faz | Código |
| --- | --- | --- | --- |
| API de IA (FastAPI) | http://127.0.0.1:8100 | Guardião, adaptador e Planejador; guarda as sessões em memória | `apps/ai-api/src/ratatouille_ai_api/main.py` |
| LLM do Montador (Node) | http://127.0.0.1:8200 | o agente (gpt-4o-mini) que conversa e chama as rotas da API como ferramentas | `packages/montador-agent/src/servidor.ts` |
| Streamlit | http://localhost:8501 | a página de testes | `apps/ai-api/demo/streamlit_app.py` |

A LLM fica num servidor Node separado porque o agente é TypeScript (AI SDK) e o Streamlit é Python.
O servidor só escuta em 127.0.0.1, e a chave da OpenAI fica nesse processo: ela nunca vai para o
navegador nem aparece na página.

## Antes da primeira vez

1. **Dependências** (da raiz do repositório): `pnpm install`. O `uv` instala o resto sozinho na
   primeira execução, inclusive o Streamlit, que não entra no `uv.lock` (`uv run --with streamlit`).
2. **Chaves**, só em variáveis de ambiente ou em `infra/.env` (o script lê esse arquivo). Nunca no
   código, num print ou no chat.
   - `OPENAI_API_KEY`: para a LLM do Montador (aba 4). Sem ela, use `--sem-llm`.
   - `GEMINI_API_KEY`: só para o RAG (`--rag`).
3. **RAG (opcional), uma vez só.** O RAG precisa do PyTorch. A versão padrão no Linux traz as
   bibliotecas da NVIDIA (mais de 5 GB); com o cache do `uv`, isso enche o disco de 32 GB do
   Codespaces e derruba o VS Code. Instale a versão só para CPU, direto no ambiente da API:

   ```bash
   cd apps/ai-api && uv sync
   uv pip install torch --index-url https://download.pytorch.org/whl/cpu
   uv pip install "sentence-transformers>=3" "pypdf>=4" "google-genai>=1"
   uv cache clean      # apaga as cópias baixadas; o ambiente continua instalado
   cd ../..
   ```

   Um `uv sync` rodado depois remove esses pacotes (eles não estão no `uv.lock`); se acontecer, repita
   os comandos. O `uv run` comum não remove.

   Para não deixar a chave no histórico do terminal:

   ```bash
   read -s OPENAI_API_KEY && export OPENAI_API_KEY   # cole e aperte Enter; nada aparece na tela
   ```

## Subir tudo

Da raiz do repositório:

```bash
bash apps/ai-api/demo/subir_demo.sh                  # matriz e fichas DE TESTE, sem RAG
bash apps/ai-api/demo/subir_demo.sh --rag            # liga a Nutripédia (precisa de GEMINI_API_KEY)
bash apps/ai-api/demo/subir_demo.sh --matriz-real    # matriz e fichas reais (hoje bloqueia tudo)
bash apps/ai-api/demo/subir_demo.sh --sem-llm        # sem a LLM (dispensa a OPENAI_API_KEY)
```

As opções podem ser combinadas. O script sobe as três peças, espera cada uma responder e, no fim,
mostra o endereço. No Codespaces, abra a aba **PORTS** e clique na porta 8501. `Ctrl+C` para tudo.

Com `--rag`, o script confere se o RAG está instalado (se não estiver, mostra os comandos acima e
para) e, antes de subir a API, prepara a Nutripédia: baixa o modelo de embeddings (cerca de 500 MB,
uma vez) e monta o índice das fichas e dos PDFs. Os PDFs ficam fora do Git, em
`packages/agents/data/nutripedia/pdfs/`; sem eles, o índice usa só as fichas. Nas próximas vezes é
rápido.

### Matriz e fichas de teste

Sem `--matriz-real`, a API lê `apps/ai-api/tests/dados/matriz_politicas_teste.csv` e as fichas de
`apps/ai-api/tests/dados/fichas/`. Elas aprovam onívora, amendoim, diabetes tipo 2 e refluxo, com o
critério "SOMENTE TESTE AUTOMATIZADO: não é revisão humana real". As fichas de teste trazem blocos
falsos: refluxo exclui limão e frituras; diabetes usa carboidrato de 45 a 55% e gordura de 20 a 35%.
Servem só para ver o fluxo funcionando; não são orientação nutricional.

Com `--matriz-real`, a API lê a matriz do repositório. Hoje todas as linhas estão pendentes, então
todo cadastro é bloqueado. É o comportamento correto até alguém aprovar as linhas.

## A página, aba por aba

A barra lateral mostra se a API e a LLM estão no ar, qual matriz e quais fichas a API está lendo e se
o RAG está ligado.

### 1 · Cadastro

O formulário do app. Ao lado de cada alergia, intolerância ou condição aparece o estado dela na
matriz ("aprovada" ou "pendente"). Você pode digitar uma declaração que não está na lista.

Ao clicar em **Enviar ao Guardião**, a página chama `POST /montador/sessoes/cadastro`, que faz:

1. **Guardião** (`analisar_cadastro`): valida o cadastro e decide o status. Uma declaração só é
   liberada se a linha dela na matriz estiver APROVADA, com política ATENDE. Com o RAG ligado, ele
   também consulta a Nutripédia para cada declaração, só para anexar evidências.
2. **Adaptador** (`integracao_guardiao.py`): monta a entrada do Planejador. As restrições vêm dos IDs
   aprovados na matriz. Exclusões, critérios e faixas vêm do bloco da ficha que a linha aprovada
   aponta, na coluna "Ficha aprovada", e só valem fichas com `revisado_por`.
3. **Planejador**: calcula as metas do dia (calculadora DRI) e prepara o Montador, o Avaliador e o SOM.

### 2 · Guardião

- **Status:**
  - PERMITIDO: nada a observar.
  - COM_CUIDADOS: tudo que foi declarado tem política aprovada; segue com avisos.
  - PENDENTE: alguma declaração sem aprovação; nada é montado, e a aba mostra as pendências.
  - NAO_PERMITIDO: fora do escopo.
- **Respostas da Nutripédia (RAG)**: o texto e as fontes (documento e página) de cada consulta. Ligar
  o RAG **não muda o plano**: a decisão vem da matriz e das fichas revisadas, não da busca.
- **Entrada do Planejador**: uma tabela diz de onde veio cada campo, e o JSON completo fica logo
  abaixo.

### 3 · Plano do dia

- **Metas**: energia do dia e faixas de carboidrato, proteína e gordura. Diz se as faixas são as
  padrão ou vieram de uma ficha, e qual.
- **Evitados e ver menos**: o que não aparece (com origem, motivo e fonte) e o que aparece menos.
  O formulário faz os mesmos pedidos que a LLM faz pelo chat (`/evitar`, `/ver-menos`), direto na API.
- **As 3 opções de cada refeição**:
  - o **Montador** gera as combinações que cabem nas metas e nas faixas, e veta restrições e evitados;
  - o **Avaliador** dá a nota (bandit LinUCB + bem-estar − ver menos) e mostra as 3 melhores. Cada
    cartão mostra kcal, porcentagem de cada macro, nota e bem-estar;
  - com faixas do Guardião, uma refeição sem combinação possível aparece como "sem opções seguras",
    com as faixas no motivo. O Montador não relaxa faixas do Guardião.
- **Escolher esta**: registra a escolha, e o Avaliador aprende (`/escolher`).
- **Trocar um item (SOM)**: busca alimentos parecidos no mapa SOM (`/substitutos`) e mostra quantos
  foram barrados pela trava (restrições, evitados, faixas, sódio). Depois troca (`/trocar`).
- **Próximo dia**: sorteia alimentos novos; o aprendizado continua.

### 4 · Conversa com a LLM

Cada mensagem vai para `POST /chat` no servidor da LLM, que roda o agente sobre a sessão criada na
aba 1. A LLM só age chamando ferramentas, que são as rotas da API. Abaixo de cada resposta, em
"Ferramentas chamadas", aparece o que ela chamou, com que entrada e o que a API devolveu. Assim dá
para conferir se o que ela disse bate com o que foi feito. Se ela disser que tirou um alimento sem
ter chamado `evitar_alimento`, é um erro dela.

Quando a LLM mexe na sessão, a aba 3 avisa que o plano mudou; clique em **Montar o dia**.

O que vale testar:

- "quais as opções do almoço?" (deve chamar `opcoes_refeicao`);
- "troca o arroz da opção 2" (`substitutos_som` e depois `trocar_item`);
- "não quero mais limão" (`evitar_alimento`) e "não curto muito batata" (`preferir_menos`);
- "tira os alimentos ácidos": não deve inventar uma lista; deve perguntar quais alimentos;
- "tenho refluxo, o que eu tiro?": não deve decidir; deve dizer que isso vai para o perfil, para o
  Guardião avaliar;
- "por que não aparece laranja?": deve responder com o motivo e a fonte em `preferencias`.

### 5 · Estado salvo

`GET /estado` mostra o que o app guardaria por pessoa entre um dia e outro: o aprendizado do
Avaliador (A e b do bandit, por refeição) e os pedidos da conversa (`_preferencias`). O botão
**Recriar a sessão com este estado** manda o mesmo cadastro com esse estado, como o app faria no dia
seguinte. Os evitados da conversa e o aprendizado continuam.

## Rodar as peças separadas

Útil para ver os logs de cada uma. Da raiz, em três terminais:

```bash
# 1. API (com a matriz de teste)
export RATATOUILLE_MATRIZ_POLITICAS=$PWD/apps/ai-api/tests/dados/matriz_politicas_teste.csv
export RATATOUILLE_FICHAS_DIR=$PWD/apps/ai-api/tests/dados/fichas
cd apps/ai-api && uv run uvicorn ratatouille_ai_api.main:app --port 8100

# 2. LLM do Montador (precisa de OPENAI_API_KEY no ambiente)
pnpm --filter @ratatouille/montador-agent servidor

# 3. Streamlit
cd apps/ai-api && uv run --with streamlit streamlit run demo/streamlit_app.py
```

Para o RAG na API: instale como em "Antes da primeira vez", `export RATATOUILLE_RAG=1` e a
`GEMINI_API_KEY` no terminal do passo 1.

Variáveis que a página lê: `AI_API_URL` (padrão http://127.0.0.1:8100) e `MONTADOR_AGENTE_URL`
(padrão http://127.0.0.1:8200).

## Problemas comuns

| O que aparece | Causa | O que fazer |
| --- | --- | --- |
| "API de IA fora do ar" | a API não subiu ou caiu | veja as mensagens do script; confira se a porta 8100 está livre |
| "LLM do Montador fora do ar" | o servidor Node não subiu | confira a `OPENAI_API_KEY`; ou suba com `--sem-llm` e use só as abas 1, 2, 3 e 5 |
| Erro 500 "Defina OPENAI_API_KEY" no chat | o servidor subiu sem a chave | exporte a chave e suba de novo |
| "A sessão não existe mais" | a API reiniciou (as sessões ficam em memória) | envie o cadastro de novo |
| Status PENDENTE com a matriz real | nenhuma linha aprovada | esperado; use a matriz de teste para ver o fluxo |
| Erro 503 com `--rag` | falta a `GEMINI_API_KEY` ou as dependências do RAG | exporte a chave; instale o RAG como em "Antes da primeira vez" |
| VS Code cai ("deadline exceeded") ao ligar o RAG | disco ou memória do Codespaces no limite (PyTorch com CUDA) | pare e ligue o Codespace em github.com/codespaces (não apague: os commits locais estão nele), rode `uv cache clean` e instale a versão só para CPU |
| Uma refeição "sem opções seguras" | as faixas da ficha não cabem nessa refeição | esperado com faixas apertadas; é o Montador se recusando a relaxar |
| Substitutos vazios | a trava barrou todos (faixas, evitados, sódio) | o número de barrados aparece embaixo; tente outro item |
