# Validação e revisão

Data: 2026-12-03. Entrega implementada com a limitação preexistente do catálogo.
Modo: pacotes afetados; comparação com HEAD e baseline anterior às alterações.

## Escopo e resultado

- Conteúdo anterior de agents: 32 arquivos versionados encontrados em example,
  além dos dados locais movidos junto das pastas; namespace isolado.
- Planejador, ferramentas, dados, testes, treinamento e demonstração migrados.
- recommendation mantém aliases compatíveis, com dependência unidirecional para agents.
- Estado transitório separado da memória LinUCB; executor com oito ferramentas,
  schemas fechados e pré-condições de escolha/troca; CLI JSON em UTF-8.
- Injeção de despensa corrigida para consulta de substitutos: antes ainda lia o
  CSV global mesmo com uma despensa fornecida. Teste reproduziu e verificou a correção.
- Documentação, CI, lockfiles, ignores e contexto do projeto atualizados.

## T0–T4 executados

Ambiente de validação virtual temporário, Python 3.14.4. O CI continua configurado
para Python 3.11; essa versão não foi executada localmente. Nenhum processo de
desenvolvimento ou serviço foi iniciado.

| Verificação                                                                       | Resultado                                                |
| --------------------------------------------------------------------------------- | -------------------------------------------------------- |
| Parse AST dos três namespaces e TOML dos três projetos                            | Aprovado                                                 |
| Ferramentas migradas comparadas com HEAD                                          | Algoritmos idênticos; só caminhos dos dados mudaram      |
| CSV, NPZ e schema migrados comparados byte a byte                                 | Idênticos                                                |
| `pytest packages/agents/tests -m "not catalogo"`                                  | 51 aprovados; 29 casos de catálogo não selecionados      |
| `pytest packages/recommendation/tests packages/agents/example/tests`              | 25 aprovados                                             |
| `pytest packages/agents/tests` completo                                           | 51 aprovados, 18 falhas e 11 erros pela despensa ausente |
| Baseline completo antes da mudança                                                | 46 aprovados, mesmas 18 falhas e 11 erros                |
| Wheel principal construído, instalado e importado fora do repositório             | Aprovado, incluindo schema e artefatos SOM               |
| Instalação simultânea do wheel, compatibilidade e exemplo                         | Aprovada; namespaces sem colisão                         |
| CLI fora do repositório: catálogo, opções com CSV controlado, ferramenta inválida | Aprovada; JSON válido e erro sem traceback               |
| `uv lock --check --project packages/agents` e recommendation                      | Aprovado                                                 |
| Prettier dos arquivos novos/alterados e `git diff --check`                        | Aprovados                                                |

Os comandos `validate:changed`/`validate` do kit Acrux não existem neste repositório;
foram substituídos pelos checks Python e de empacotamento acima. Testes também
executados contra o wheel instalado, sem pythonpath apontando para o código fonte.
Os três ciclos novos de contrato, validação de argumentos e despensa injetada
tiveram falha reproduzida antes da implementação e passaram após a correção.

## Revisão de arquitetura e segurança

Revisão sequencial, sem agentes adicionais. A implementação principal não importa
recommendation nem example; a compatibilidade aponta para o namespace canônico.
Regras obrigatórias continuam no código; o executor não oferece atributos livres,
SQL, shell, acesso a provedores ou configuração de restrições por ferramenta.
Uma instância é de uma pessoa/sessão e não implementa concorrência ou autorização.
Modelos, prompts e API têm somente documentação de extensão futura. Sem segredos,
novo ambiente de aplicação, banco ou serviços.

## Limitações e verificações não realizadas

- Falta `data/despensa.csv`: impede execução padrão e os 29 casos completos;
  não foi fabricado um catálogo para esconder a pendência.
- example é arquivo histórico e fica fora do Prettier; seus protótipos incluem
  HTML com fechamento inválido já existente. Não foi alterado como parte da migração.
- Sem validação clínica, chamadas Gemini/RAG reais, web/E2E, implantação ou
  pipelines GitHub remotos; essas integrações não foram alteradas/ativadas.
- Alterações locais anteriores em package.json foram mantidas; os textos locais
  de recommendation foram preservados em agents/docs/motor.md e os demais
  READMEs receberam somente ajustes relacionados à migração/formatação.

## Overlays e skills aplicados em ordem

better-prompt → route-feature → spec-feature → plan-feature → TDD Acrux →
architect-review → security-review. Gates pré/pós-implementação aplicados ao
escopo autorizado pelas duas mensagens do usuário. Sem delegação.
