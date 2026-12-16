# Resultado do porte

Data: 2026-12-07. Destino: `feat/recommendation-ddd-refactor`, base `87df946`.
Origem obtida por fetch: `origin/feat/montador-llm-nutricionista`, commits
`07489d4` e `40671d4`. Criada também a branch local de acompanhamento da origem.
As alterações foram aplicadas no working tree da branch de destino.

## Recursos usados, em ordem

1. Acrux: triage e guardrails; better-prompt para delimitar o porte;
   grill-with-docs para conferir decisões no código; route-feature e SDD full.
2. TDD Acrux: falha observada e correção por comportamento, começando por
   programação de refeições, metas, porções, amostragem, totais e avaliação.
3. Revisão de segurança focada em validação de entrada, restrições determinísticas,
   continuidade de sessões e preservação dos limites do transporte Django.

Execução sequencial, sem subagentes. A solicitação autorizou o porte do
comportamento da origem; as adaptações seguem as responsabilidades existentes.

## Artefatos

- Regras nutricionais em `tools/regras_nutricionais/`: metas de carboidrato,
  gordura, ferro/B12 e pontuação, sem premiar proteína além do mínimo.
- Geração em `tools/geracao_cardapio/`: escala POF, solver de porções, filtros
  por refeição/grupo, variedade de proteína e corte por subtipo.
- `agent.py`, catálogo de ferramentas, schemas e prompt: 3/5 refeições, dois
  lanches, micronutrientes nos totais/percentuais e diversidade no dia.
- `sessao.py`: programação persistida em novos snapshots; snapshots anteriores
  continuam sendo lidos como programação legada de 4 refeições.
- Django: metadados usam as metas da entrada completa; cadastro traduz os nomes
  de refeições e recusa combinações não suportadas; catálogo transmite ferro/B12
  quando disponíveis. Não houve migração de banco.
- `data/despensa.csv` e `data/tbca_som.csv`: idênticos byte a byte aos arquivos
  da branch fonte, com 6.131 e 2.556 linhas de dados, respectivamente.
- `scripts/comparar_saidas.py`: import atual, data inicial fixa/configurável,
  UTF-8 explícito e duração real no rodapé dos gráficos.
- Testes, documentação, instruções do projeto e CI atualizados. CI passa a
  executar a suíte inteira, incluindo o catálogo agora versionado.

FastAPI, cliente TypeScript e demonstração nos diretórios antigos não foram
recriados. Seus comportamentos relevantes estão nos contratos/conversa Python
e no transporte Django. Foram preservadas as correções atuais de classificação
de alimentos, as confirmações externas à LLM e o aprendizado LinUCB.

## Validação executada

| Nível    | Evidência                                                                    | Resultado                                       |
| -------- | ---------------------------------------------------------------------------- | ----------------------------------------------- |
| Baseline | Pytest do Planejador, `-m "not catalogo"`                                    | 236 passaram; 30 dependiam do CSV então ausente |
| T0       | Parse de todos os Python alterados e validação dos JSON Schemas              | Passou                                          |
| T0       | Prettier nos Markdown/JSON/YAML alterados e `git diff --check`               | Passou                                          |
| T1–T3    | `python -m pytest packages/agents/agent-planejador/tests -q --tb=short`      | **289 passaram**, incluindo catálogo            |
| T2/T4    | `manage.py test apps.tests --noinput`, PostgreSQL 17 descartável             | **140 passaram**                                |
| T0/T2    | Django `check`, `makemigrations --check --dry-run`, `spectacular --validate` | Sem erros e sem migrações novas                 |
| Script   | `coletar --dias 1 --data-inicio 2026-12-01`                                  | 4 perfis × 5 regiões; 297 registros de opções   |
| Script   | Modo `graficos`, matplotlib em ambiente temporário uv                        | 3 PNGs e resumo Markdown gerados                |

O teste dos gráficos usou a mesma coleta nas duas entradas para verificar o
pipeline de leitura, métricas e exportação; não constitui comparação estatística
entre versões nem avaliação clínica.

O projeto não fornece `validate:changed`/`validate` no package.json; os comandos
Python/Django documentados foram usados em seu lugar, com escopo identificado
pelo diff contra `HEAD` e arquivos novos. A suíte completa da API exigiu um
PostgreSQL descartável porque a credencial local não permite criar banco de
testes. O runner de teste usou chave RSA DER descartável, sem credenciais reais.

## Limitações e revisão

- Sem bloqueadores pendentes. Não houve chamadas reais à OpenAI, treinamento do
  SOM, execução do frontend ou alterações em banco operacional.
- Os testes do web-app não foram executados: nenhum código frontend mudou.
- Novos perfis JSON permitem somente 3 ou 5 refeições; `lanche` permanece nos
  contratos de operação para sessões legadas. A refeição precisa existir no plano.
- Campos extras e listas inválidas são recusados. Os seis nutrientes básicos
  continuam obrigatórios; apenas ferro/B12 ausentes admitem zero por compatibilidade.
- Restrições, vetos, confirmação externa e titularidade foram preservados;
  não foram introduzidos segredos nem dependências de produção.
