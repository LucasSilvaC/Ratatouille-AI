# MLOps do RatatouilleAI

Como as partes de aprendizado e de IA (Guardião, Nutripédia, Montador, Avaliador com bandit e LLMs) são
testadas, versionadas, monitoradas e empacotadas.

| Etapa                   | O que garante                                                                                             | Onde                                                                            |
| ----------------------- | --------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------- |
| Integração contínua     | todo pull request roda os testes do Planejador, da API de IA, dos agentes e do agente TS                  | `.github/workflows/ci.yml`                                                      |
| Portão de segurança     | nenhum alimento proibido no cardápio e nenhum cadastro bloqueado liberado, com a matriz e as fichas reais | `apps/ai-api/tests/test_seguranca_cardapio.py`                                  |
| Avaliação da Nutripédia | a qualidade da busca e das respostas do RAG não cai                                                       | `.github/workflows/avaliacao-ia.yml`, `packages/agents/evals/nutripedia/`       |
| Versões (linhagem)      | cada sessão sabe com que matriz, fichas, dados e modelos foi criada                                       | `GET /versoes`, `mlops.py`                                                      |
| Estado do bandit        | o Avaliador continua aprendendo entre sessões e reinícios                                                 | `RATATOUILLE_MLOPS_DIR/estado/`                                                 |
| Eventos e monitoramento | o que foi mostrado, escolhido e recusado, e o tempo de cada rota                                          | `RATATOUILLE_MLOPS_DIR/eventos/`, `GET /metricas`, `scripts/relatorio_mlops.py` |
| Empacotamento           | a API sobe igual em qualquer máquina, com o índice do RAG já montado                                      | `infra/docker/Dockerfile.ai-api`                                                |

## 1. Integração contínua

`ci.yml` tem, além do front (`verify`) e dos agentes (`agents`):

- `planejador`: `packages/recommendation`, com `uv run --locked` (falha se o `uv.lock` estiver desatualizado);
- `ai-api`: `apps/ai-api`, incluindo o portão de segurança e os testes de MLOps;
- `montador-agent`: testes e checagem de tipos do agente TS, sem chamar a OpenAI.

Nenhum desses jobs usa chave de API nem o PyTorch.

## 2. Portão de segurança do cardápio

`test_seguranca_cardapio.py` usa a matriz e as fichas do repositório (não as de teste) e o RAG desligado.

- **Cadastros que devem passar** (vegana, vegetariana, lactovegetariana, pescetariana, amendoim e lactose,
  gergelim, glúten, crustáceos e peixe): confere que as restrições esperadas estão em vigor e monta 2 dias
  com as 5 refeições. Cada alimento de cada opção é conferido de dois jeitos:
  1. pela regra da própria restrição (coluna da TBCA ou da despensa e palavras proibidas), a mesma que o
     Avaliador usa;
  2. por uma lista de palavras escrita no teste, independente, para pegar um erro na regra.

  Nenhuma refeição pode ficar sem opção segura.

- **Cadastros que devem ser barrados**: Diabetes tipo 1 e Frutose (NAO_PERMITIDO pela matriz), gestante e
  lactante (NAO_PERMITIDO) e uma alergia digitada à mão (PENDENTE).

Quem mudar a matriz, as fichas, o mapa de restrições, a despensa ou o Avaliador e quebrar uma dessas
garantias tem o pull request barrado. Ao escrever o teste, a segunda conferência achou três preparações que a
TBCA marca como veganas mas levam leite ou mexilhão (dois cuscuz com leite e o arroz com mexilhão): as regras
de `vegano` e `vegetariano` em `restricoes.py` agora também conferem o nome.

## 3. Avaliação da Nutripédia

`avaliacao-ia.yml` roda toda segunda-feira e sob demanda (Actions > Avaliação da IA > Run workflow).

- Sem marcar nada: só a busca (`avaliar.py --so-busca`), sem chave.
- Com "Avaliação completa": também as respostas do Gemini (precisa do segredo `GEMINI_API_KEY` no
  repositório).

As métricas (acerto da busca por método e k; na completa, recusa das perguntas de fora, citação e
fidelidade) vão para `resultados/metricas.json` e são comparadas com `linha_de_base.json`. Se alguma cair
mais de 5 pontos percentuais, a execução falha. As métricas e o relatório ficam como artefato da execução.

Os PDFs da bibliografia não estão no Git (direitos autorais), então na CI o índice tem só as fichas. Por
isso a linha de base da CI sai da própria CI:

1. rode a avaliação uma vez pela aba Actions;
2. baixe o artefato `avaliacao-nutripedia` e copie o `metricas.json` para
   `packages/agents/evals/nutripedia/linha_de_base.json`;
3. faça commit.

Localmente, com os PDFs, `python evals/nutripedia/avaliar.py --so-busca --atualizar-linha-de-base` grava a
linha de base desse ambiente. Não a suba no lugar da linha de base da CI: os números não são comparáveis.

O agendamento (`schedule`) só roda a partir da branch padrão do repositório; antes disso, use o botão Run
workflow.

## 4. Versões, estado e eventos

Tudo em disco fica em `RATATOUILLE_MLOPS_DIR`. Sem essa variável, nada é gravado e só as métricas em
memória funcionam (é o que acontece nos testes). A demo (`subir_demo.sh`) usa `.mlops/` na raiz, fora do
Git. Na imagem Docker é `/data/mlops`: monte um volume ali.

### Versões

`GET /versoes` devolve:

- o hash (sha256, 12 caracteres) da matriz, das fichas, da despensa, da TBCA, do SOM e dos alimentos
  regionais;
- os modelos: LLM do Montador, embeddings e LLMs do RAG;
- o commit e se o RAG está ligado;
- um `id` que resume tudo.

A resposta de criação de sessão traz esse `id` em `versao`, e todos os eventos da sessão também. Quando um
cardápio muda, dá para saber se foi a matriz, uma ficha, os dados ou o código.

### Estado do bandit

O estado do bandit é salvo a cada escolha, a cada "não quero ver" e a cada "ver menos". O que fica salvo:

- as matrizes A e b do LinUCB, por refeição;
- os pedidos feitos na conversa.

Ele é salvo por pessoa em `estado/<pseudônimo>.json`. Quando a mesma `chave_pessoa` cria outra sessão sem
mandar `estado_bandit`, o estado é recuperado e a resposta traz `estado_recuperado: true`. Sem
`chave_pessoa`, nada é salvo.

### Eventos

Os eventos ficam em `eventos/AAAA-MM-DD.jsonl`, um por linha:

| Evento             | Quando                       | Campos principais                                     |
| ------------------ | ---------------------------- | ----------------------------------------------------- |
| `sessao_criada`    | sessão criada                | rota, pseudônimo, versão, estado recuperado           |
| `guardiao_recusou` | cadastro barrado             | status (NAO_PERMITIDO, PENDENTE…)                     |
| `opcoes_mostradas` | `/opcoes` ou `/dia`          | refeição, códigos TBCA das 3 opções, notas, bem-estar |
| `sem_opcao_segura` | nada respeitou as restrições | refeição                                              |
| `escolha`          | `/escolher`                  | posição, códigos, nota, se era a de maior nota        |
| `troca`            | `/trocar`                    | posição, grupo, código novo                           |
| `pedido_conversa`  | `/evitar` ou `/ver-menos`    | só o tipo do pedido                                   |
| `requisicao`       | toda rota                    | rota (sem o id), status HTTP, tempo em ms             |

### Privacidade (LGPD)

- A pessoa aparece só como pseudônimo: `sha256(RATATOUILLE_MLOPS_SAL + chave_pessoa)`. Em produção, defina
  `RATATOUILLE_MLOPS_SAL` como segredo.
- Os eventos não guardam:
  - o cadastro;
  - as declarações de saúde;
  - as restrições em vigor;
  - os termos pedidos na conversa;
  - o texto do Guardião.
- Os termos da conversa ficam só no estado da pessoa, porque o bandit precisa deles.

`tests/test_mlops.py` confere que nada disso vaza para os eventos.

## 5. Monitoramento

`GET /metricas` conta desde que a API subiu:

- requisições e tempo (p50 e p95) por rota;
- status do Guardião;
- refeições mostradas e sem opção segura;
- escolhas por posição e taxa de escolha da opção de maior nota;
- estados recuperados.

A aba **6 · MLOps** do Streamlit mostra as versões e essas métricas.

Para o histórico, o relatório lê os eventos:

```bash
cd apps/ai-api
uv run python scripts/relatorio_mlops.py --pasta ../../.mlops --saida relatorio_mlops.md
```

| Seção                        | O que olhar                                                                                                                              |
| ---------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| Versões em uso               | quantas sessões saíram de cada versão                                                                                                    |
| Guardião                     | proporção de cadastros criados e recusados por status; uma subida de PENDENTE indica declaração nova sem política na matriz              |
| Opções e escolhas por semana | refeições sem opção segura (deve ficar em 0%), concordância com o Avaliador (escolher ao acaso dá cerca de 33%), trocas de item          |
| Aprendizado do bandit        | concordância pela ordem da escolha de cada pessoa (1–10, 11–30, 31–100, 101+); se o bandit aprende o gosto, sobe nas faixas mais adiante |
| Variedade                    | alimentos diferentes escolhidos por pessoa e dia                                                                                         |
| Serviço                      | p50, p95 e erros 5xx por rota                                                                                                            |

## 6. Imagem Docker da API

```bash
docker build -f infra/docker/Dockerfile.ai-api \
  --build-arg GIT_COMMIT=$(git rev-parse --short=12 HEAD) -t ratatouille-ai-api .
docker run -p 8100:8100 -v ratatouille-mlops:/data/mlops \
  -e RATATOUILLE_MLOPS_SAL=<segredo> ratatouille-ai-api
```

- Com `--build-arg RAG=1`, a imagem instala o PyTorch só para CPU e o sentence-transformers. Ela também
  monta o índice da Nutripédia durante o build, com os PDFs que estiverem em
  `packages/agents/data/nutripedia/pdfs/`.
- A chave do Gemini entra só na hora de rodar (`-e GEMINI_API_KEY=...`), nunca no build.
- A imagem roda com usuário sem privilégios e tem verificação de saúde em `/health`.

## O que ainda não está coberto

- **Avaliação offline de políticas do bandit** (comparar políticas novas usando os eventos antigos): exige
  registrar a probabilidade de cada opção ser mostrada, o que o LinUCB determinístico não tem.
- **Avaliação do Guardião na CI**: continua manual, em planilha, porque depende de revisão das
  nutricionistas.
- **Custo e tokens das LLMs**: o servidor TS do Montador e o Gemini do RAG ainda não contam tokens nos
  eventos.
- **Retenção dos eventos**: ainda não há rotina que apague eventos antigos; defina um prazo (por exemplo, 90
  dias) antes de usar com pessoas reais.
