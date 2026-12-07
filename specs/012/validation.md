# Validação da centralização Python

Data: 2026-12-04. Base: `1681333`. Escopo: pacote do Planejador, remoção da
implementação TypeScript, consolidação da API e ajuste de comandos/documentação.
Execução sequencial, sem chamadas reais ao provedor.

## Resultado

`packages/agents/agent-planejador/` concentra motor, executor, conversa, CLI,
modelos, prompts, FastAPI e testes. `packages/montador-agent` foi removido.
`apps/ai-api` mantém somente um README indicando a localização atual; não possui
outro projeto Python. O histórico de decisões da spec 011 descreve o estado
anterior e é sucedido por esta spec.

## TDD e regressão

Baseline: 162 testes determinísticos e 13 HTTP passando; 30 dependem do catálogo.
As primeiras execuções das novas fatias falharam por ausência da conversa/modelo,
propagação de argumentos inválidos, ausência do contexto de avisos, explicação
não registrada, limite inválido aceito e falta da data real após `novo_dia`.
Cada comportamento passou após sua implementação na porta pública correspondente.

| Check                                                  | Resultado                                                                                                                                                     |
| ------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Suíte central em Python 3.11, instalação pelo lockfile | 195 passaram; 30 casos `catalogo` não selecionados                                                                                                            |
| Conversa Python                                        | 15 casos: execução real, histórico, avisos, privacidade, erros, limites, falta de opções, escolha/aprendizado e novo dia                                      |
| SDK OpenAI                                             | 3 casos com transporte HTTP simulado: tradução dos contratos, sanitização de erros e integração SDK → conversa → executor → motor real                        |
| CLI Python                                             | 2 casos em subprocesso: início/saída sem servidor e orientação sobre credencial ausente                                                                       |
| HTTP temporário                                        | 13 casos preservados no pacote central                                                                                                                        |
| Compatibilidade recommendation                         | 1 passou                                                                                                                                                      |
| Instalação Python                                      | `uv sync --locked --extra dev --extra api --extra llm --python 3.11` passou                                                                                   |
| Distribuição                                           | sdist e wheel construídos; código, prompt e dados verificados no wheel; import isolado não carrega OpenAI nem FastAPI                                         |
| Servidor real                                          | Novo caminho `ratatouille_agents.agents.planejador.api.http:app` iniciado em loopback; health, sessão, idade de 18 anos, opções e avisos verificados por HTTP |
| Lint Python                                            | Ruff com `F,E9` passou; módulos novos e API formatados com Ruff                                                                                               |
| Workspace                                              | `pnpm install --frozen-lockfile` passou com apenas os dois projetos Node restantes                                                                            |
| Formatação/documentação                                | `pnpm format:check`, parse Python/TOML, links locais e `git diff --check` passaram                                                                            |

## Revisões

Arquitetura: o protocolo em `models/base.py` é independente de provedor. O SDK
fica no extra `llm`; FastAPI no extra `api`. A conversa usa o catálogo do executor,
incluindo `explicar`, e não depende de servidor HTTP. CLI, conversa e API usam
a mesma serialização. Schemas e regras de idade/PAL foram preservados.

Segurança: ferramentas não registradas, argumentos extras e exportação `estado`
são recusados na conversa. O perfil completo e as matrizes LinUCB não são
colocados no contexto do modelo. Avisos são enviados desde o início. O SDK usa
timeout de 30 segundos, até duas tentativas adicionais e `store=False`; o loop
da conversa limita chamadas ao modelo. Os erros de provedor são sanitizados.
A API continua temporária, local, sem autenticação, com sessões limitadas em
memória e operações serializadas; não foi exposta na rede.

## Limitações

Não houve chamada paga nem validação de respostas de uma LLM real. Os 30 testes
que exigem `despensa.csv` completo continuam indisponíveis; os testes executados
usam alimentos reais da TBCA em uma despensa reduzida. A dependência FastAPI
emite um aviso de depreciação de OpenTelemetry. Build e E2E do web-app não foram
repetidos, pois não houve alteração de interface ou de seu código. Não há
persistência do histórico, autorização multiusuário ou validação clínica.

Um teste de início da CLI excedeu o limite inicial de 15 segundos em ambiente
recém-instalado. A execução diagnóstica completou normalmente; o limite de teste
foi ajustado para 30 segundos e a suíte completa passou.
