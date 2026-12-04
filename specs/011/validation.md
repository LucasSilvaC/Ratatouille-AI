# Validação do merge

Data: 2026-12-04. Destino: `feat/recommendation-ddd-refactor`, base `fa7d9ce`.
Origem: `feat/montador-llm`, commit `54f5afe`. Modo: checks explícitos por pacote,
T0–T4. O repositório não define `validate:changed` nem `validate`; foram usados
os comandos reais dos pacotes e os checks do web-app.

## Resolução dos conflitos

- As alterações de `dri.py`, `montador.py` e `planejador.py` foram portadas para
  `tools/regras_nutricionais/metas_dri.py`,
  `tools/geracao_cardapio/montador_combinacoes.py` e `agent.py` atuais.
- `recommendation` continua somente compatibilidade, incluindo `SemOpcoesSeguras`.
- O contrato Guardião foi movido para os testes do pacote canônico e adaptado
  à despensa controlada de testes; não depende do catálogo completo ausente.
- A FastAPI usa `ratatouille-agents`, o schema de entrada e o executor atuais.
- O lockfile pnpm foi regenerado, preservando `motion` e `next typegen` do
  web-app. O `package-lock.json` introduzido pela origem não foi incorporado.

## Evidências

| Check                                | Resultado                                                                                                                                                        |
| ------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Baseline antes do merge              | 51 testes do Planejador e 1 de compatibilidade passaram                                                                                                          |
| TDD idade mínima                     | Falhou aos 18; passou após portar a regra e o aviso                                                                                                              |
| TDD PAL contínuo                     | Falhou por argumento ausente; passou após portar o comportamento                                                                                                 |
| TDD entrada Guardião                 | Falhou por exigir atividade; passou aceitando PAL                                                                                                                |
| TDD sem opções e posição inválida    | Falharam no contrato anterior; passaram com resposta explícita e validação                                                                                       |
| TDD precisão decimal                 | HTTP recusou PAL 1,88; passou após compartilhar validação decimal entre CLI e API                                                                                |
| Planejador sem catálogo              | 162 passaram; 30 casos dependentes do catálogo não selecionados                                                                                                  |
| Compatibilidade recommendation       | 1 passou                                                                                                                                                         |
| FastAPI                              | 13 passaram: sessões, PAL, idade, avisos, opções, SOM, troca, escolha, memória, erros e catálogo ausente                                                         |
| LLM simulado                         | 5 passaram; tipos também passaram                                                                                                                                |
| HTTP entre linguagens                | Cliente/agente TypeScript com LLM simulada → servidor FastAPI real → executor canônico; verificadas opções, avisos, escolha, memória e recusa de código inválido |
| Python 3.11 isolado, lockfile da API | 13 testes HTTP e 162 testes do Planejador passaram com `uv run --locked --extra dev --python 3.11`                                                               |
| Workspace                            | `pnpm install --frozen-lockfile` passou                                                                                                                          |
| Web-app                              | `pnpm lint`, `pnpm typecheck`, `pnpm test:unit` (45 testes) e `pnpm build` passaram                                                                              |
| Formatação                           | `pnpm format:check` passou                                                                                                                                       |
| Parse/links                          | Python e TOML alterados válidos; links Markdown locais verificados                                                                                               |
| Auditoria                            | `pnpm audit --audit-level high` passou; 0 altas/críticas e 1 moderada transitiva de desenvolvimento em `drizzle-kit → esbuild`                                   |

## Revisão arquitetural e de segurança

Motor e restrições permanecem em Python, independentes de FastAPI e do provedor.
O cliente TypeScript mantém uma porta HTTP substituível por Django. Entrada de
sessão usa JSON Schema e argumentos de ferramentas usam o executor; campos
extras das requisições são recusados. Metas e porções não são geradas pela LLM.

As sessões em memória não oferecem isolamento autenticado entre usuários.
O comando central inicia apenas em loopback, com um worker, operações do motor
serializadas, limite de sessões e logs de acesso desativados. A telemetria nativa
da FastAPI fica desativada, evitando instrumentação de perfis e incompatibilidade
observada entre sua API de logs e OpenTelemetry 1.46. Chaves ficam no ambiente;
nenhuma chamada real ao provedor foi feita nos testes.

## Limitações

O catálogo completo segue ausente; 30 testes marcados `catalogo` não foram
executados. O novo exemplo de perfil amplia de 29 para 30 os casos dependentes
desse arquivo. Não houve teste clínico, integração ao web-app ou E2E autenticado
de navegador, pois a interface não mudou. O provedor foi simulado: os testes
verificam a orquestração, não a fidelidade de respostas de uma LLM real.
Dependências FastAPI/Starlette emitem dois avisos de depreciação na suíte HTTP.
A vulnerabilidade moderada transitiva de desenvolvimento permanece fora deste merge.
