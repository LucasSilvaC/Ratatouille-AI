# Migração Guardião/RAG para a arquitetura Django

## Referências e escopo

Data da investigação: 2026-12-15. Base: `154ab765fed5f0be78c65f6e62390d965788ebaa`
(`feat/recommendation-ddd-refactor`). Origem: `4cc7aaf7a0d256556ac5d607b84606fd5805424d`
(`integraçao-rag-guardiao`). Referências locais e remotas locais coincidem; `git ls-remote` confirmou os mesmos hashes no servidor. Nenhum fetch/push foi feito.
No inventário inicial, o merge da árvore original permaneceu pendente com 42 caminhos não resolvidos.
Após solicitação do usuário, os conflitos foram resolvidos na árvore principal; veja [a consolidação](merge-resolution.md).
Essa árvore não é fonte de código. Implementação na branch `feat/migrate-guardiao-ddd`,
worktree irmã `ratatouille-ai-guardiao-migration`, criada diretamente da base.

Preservar o Planejador atual, sua conversa e seus módulos. HTTP somente em `apps/api`
(Django). Não restaurar recommendation, montador-agent, ai-api ou FastAPI.
Configuração e inicialização permanecem em `infra/`; nenhuma operação sobre dados reais.

## Plano e tarefas

As responsabilidades abaixo foram definidas antes de editar código. Na investigação,
os subagentes não possuem arquivos de escrita. O coordenador consolida contratos e
atribui superfícies exclusivas antes de cada implementação.

| Tarefa | Responsável          | Objetivo e arquivos exclusivos                                                            | Dependências   | Critério de aceite                                                                         | Estado                       |
| ------ | -------------------- | ----------------------------------------------------------------------------------------- | -------------- | ------------------------------------------------------------------------------------------ | ---------------------------- |
| I1     | inventory            | Somente leitura: Guardião, RAG, políticas, fichas, demos, docs e testes da origem         | Nenhuma        | Símbolos, comportamentos, destinos e divergências comprovados por commits                  | Concluída                    |
| I2     | planner              | Somente leitura: lacunas e baseline do Planejador                                         | Nenhuma        | Distinguir funcionalidades existentes das lacunas; suite inicial registrada                | Concluída                    |
| I3     | django               | Somente leitura: cadastro, HTTP, sessões, catálogo e baseline Django                      | Nenhuma        | Reutilizar autorização, cifragem, expiração e concorrência; identificar contratos afetados | Concluída                    |
| C1     | coordenador          | `docs/migration-guardiao*`, manifesto e comparação de catálogos; contratos compartilhados | I1–I3          | Matriz semântica, destinos por conteúdo e decisões registradas                             | Concluída: T_CAT/T_ARQ/T_DOC |
| P1     | planner              | Restrições, exclusões e faixas nos módulos atuais; ownership definido abaixo              | C1             | Geração, avaliação e trocas respeitam regras; faixas obrigatórias nunca relaxadas          | Concluída: T_PL              |
| P2     | planner              | Preferências, snapshots e invalidação; ownership definido abaixo                          | P1             | Persistência e restauração; ações antigas não reaplicam alimento vetado                    | Concluída: T_PL/T_D          |
| G1     | inventory            | Guardião/RAG sem transporte HTTP; ownership definido abaixo                               | C1, decisão S1 | Estados permitidos/bloqueados/pendentes e falhas simuladas; sem autoridade clínica do LLM  | Concluída: T_G               |
| D1     | django               | Casos de uso Django e testes; ownership definido abaixo                                   | P1, G1         | Cliente não fornece aprovação; titularidade/JWT/cifragem/CAS preservados                   | Concluída: T_D               |
| V1     | revisor independente | Somente leitura do diff e execução de validação                                           | P1–D1          | Rastreabilidade, regressões, integridade e segurança revisadas                             | Concluída: T_REV             |

Cada etapa termina com validação real e atualização desta matriz. Estados concluídos
exigem implementação/equivalente e evidência de teste, não apenas destino previsto.

## Decisão S1: autoridade de regras de saúde

Evidência na origem: `packages/agents/src/ratatouille_agents/agents/guardiao_api.py`,
`analisar_cadastro`, promove `SugestaoPoliticaGuardiao` com política ATENDE em
`RegraOperacionalGuardiao`, embora a sugestão continue pendente de avaliação. A condição
é removida de `condicoes_pendentes`. `apps/ai-api/src/ratatouille_ai_api/integracao_guardiao.py`,
`entrada_planejador_do_guardiao`, aceita essas regras. O contrato
`packages/agents/docs/contrato-rag-guardiao.md` proíbe criar regra clínica nova por LLM;
o README das fichas declara ausência de revisão nutricional.

Proposta recomendada: evidências e sugestões RAG não liberam atendimento nem viram
restrições clínicas executáveis. Somente políticas versionadas e explicitamente
aprovadas no servidor podem fazê-lo. Ausência, contradição ou falha de consulta mantém
o resultado pendente/bloqueado conforme o risco. `ResultadoGuardiao`, `revisado_por`
e aprovação do cliente nunca conferem autorização. Aprovar essa arquitetura não
aprova clinicamente nenhuma ficha. Alternativa: Guardião/RAG apenas consultivo, sem
liberação de planejamento clínico nesta migração.

Estado: aprovada explicitamente pelo usuário em 2026-12-15. Somente políticas
aprovadas no servidor liberam regras de saúde. A aprovação define o comportamento
do software; não constitui revisão clínica dos conteúdos históricos.

## Atribuição de implementação e contratos compartilhados

- P1/P2/P3, `planner`: todos os módulos Python e testes de `agent-planejador/` e
  `prompts/planejador.md`. Não edita schemas JSON, pyproject, lockfile ou README.
  P1 aplica IDs e exclusões, P2 faixas obrigatórias, P3 preferências e snapshots.
- G1, `inventory`: exclusivamente `packages/agents/agent-guardiao/**`, pacote novo
  mapeado para `ratatouille_agents.agents.guardiao`; inclui testes, docs, fichas,
  matriz, avaliação e Nutripédia. Não importa `example` e não oferece HTTP.
- D1, `django`: exclusivamente `apps/api/apps/planning/**`,
  `apps/api/apps/tests/**` e `apps/api/README.md`. Reutiliza PUT do perfil e rotas
  existentes; nenhuma restauração do transporte antigo.
- C1, coordenador: schemas JSON compartilhados, documentação raiz, infraestrutura,
  manifesto, auditoria de catálogos e fixture versionado. Nenhum outro agente
  escreve nessas superfícies. Revisão independente começa após a implementação.

Entrada canônica mantém contrato atual e acrescenta `ingredientes_excluidos`
(`identificador`, proveniência opcional), `criterios_excluidos`
(`frituras`, `ultraprocessados`, `embutidos`) e `faixas_macro`
(`carboidrato_pct`, `gordura_pct`, `revisado_por` como proveniência).
Novos métodos/ferramentas: `evitar_alimento(termo)`, `preferir_menos(termo)`,
`preferencias()` e `metas_macro()`. As duas mutações exigem confirmação externa
na conversa. Interseção de faixas incompatíveis recusa a entrada; faixas de
política não participam do relaxamento de metas flexíveis.

Guardião oferece `guardiao_api.analisar_cadastro` e
`integracao.entrada_planejador_do_guardiao`, recebendo políticas carregadas no
servidor. Django converte seu cadastro existente, preservando formato e unidades
públicos. Sessão explícita continua disponível sem perfil, conforme contrato
atual; quando existe perfil, bloqueios e regras desse perfil prevalecem.

## Matriz de migração

O manifesto de arquivos complementa esta matriz; não substitui a rastreabilidade
de capacidades, regras e casos de borda. Os caminhos da origem são relativos ao
commit funcional; os destinos pertencem à branch limpa de migração.

| ID  | Capacidade/regra/dado                                          | Origem e símbolo                                                                                     | Comportamento esperado                                 | Equivalente atual                               | Destino                                              | Ação                | Responsável                  | Testes                                                                | Estado                                           | Justificativa                                                                                    |
| --- | -------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------- | ------------------------------------------------------ | ----------------------------------------------- | ---------------------------------------------------- | ------------------- | ---------------------------- | --------------------------------------------------------------------- | ------------------------------------------------ | ------------------------------------------------------------------------------------------------ |
| S1  | Autoridade clínica                                             | `guardiao_api.analisar_cadastro` / `entrada_planejador_do_guardiao`                                  | Sugestão não autoriza regra clínica                    | Restrições determinísticas e perfil validado    | Guardião + caso de uso Django                        | Substituir          | inventory/django             | LLM com ID/citação não libera política pendente                       | Validado: T_G/T_D                                | Decisão explícita do usuário; runtime contradizia contrato                                       |
| G01 | Cadastro estrito, ≥18, PAL 1,40–2,40/0,01                      | origem `guardiao.CadastroGuardiao`, `idade_em`                                                       | Limites, datas e refeições válidos                     | `planning/cadastro_adapter.py`                  | `agent-guardiao/guardiao.py` e adaptador Django      | Adaptar             | inventory/django             | Testes origem `test_guardiao.py` e atuais `test_planning_cadastro.py` | Validado: T_G/T_D                                | Preservar limite Django de peso 300 kg; origem tinha 250 kg                                      |
| G02 | IMC sem arredondar: 18,5 inclusivo a 35 exclusivo              | `CadastroGuardiao.faixa_imc`                                                                         | Bloqueio determinístico nos limites                    | Adaptador cadastro                              | Guardião + Django                                    | Adaptar             | inventory/django             | Limites precisos de IMC                                               | Validado: T_G/T_D                                | Não transformar elegibilidade em diagnóstico                                                     |
| G03 | Gestação/lactação/amamentação                                  | `guardiao_api.analisar_cadastro`                                                                     | Bloquear fora do escopo                                | Adaptador e calculadora atuais                  | Mesmos módulos, G1                                   | Reutilizar          | inventory/django             | `test_guardiao_api.py`, testes cadastro                               | Validado: T_G/T_D                                | Restrições já existem; preservar regras                                                          |
| G04 | Quatro estados e impedimentos coerentes                        | `StatusAtendimento`, `ResultadoGuardiao.validar_coerencia_status`                                    | PERMITIDO/COM_CUIDADOS/PENDENTE/NAO_ATENDIDO           | Status Django ATENDE/PARCIAL/BLOQUEIA           | Contrato interno G1; envelope Django atual           | Adaptar             | inventory/django             | Status sem impedimentos inconsistentes                                | Validado: T_G/T_D                                | Sem mudar desnecessariamente contrato público                                                    |
| G05 | Perguntas e pendências com rodada limitada                     | `PendenciaGuardiao`                                                                                  | Preservar contrato de esclarecimento                   | Sem executor completo                           | G1 modelos; histórico ZIP                            | Arquivar/Adaptar    | inventory                    | Validação de campo/pergunta/rodada                                    | Contrato preservado: T_G; fluxo futuro arquivado | Origem não implementa diálogo completo de esclarecimento                                         |
| G06 | Proveniência e exclusão individual                             | `RestricaoGuardiao`, `IngredienteExcluido`                                                           | Separar declaração, derivação e fonte                  | `nao_gosta`, restrições atuais                  | G1 → entrada canônica → Planejador                   | Adaptar             | inventory/planner            | Relação/proveniência compatível e vetos ativos                        | Validado: T_G/T_D                                | Texto de fonte não é autorização                                                                 |
| G07 | Contaminação cruzada                                           | `analisar_cadastro`                                                                                  | Aviso mesmo quando bloqueado                           | Avisos Django                                   | G1 e resultado Django                                | Adaptar             | inventory/django             | Aviso para alergia; não garante ausência de traços                    | Validado: T_G/T_D                                | Aviso separado de veto executável                                                                |
| G08 | Mapas estilos/alergias/intolerâncias                           | `integracao_guardiao.mapear_restricoes_deterministicas`                                              | Escolha não equivale a alergia                         | Mapeamentos cadastro atuais                     | `agent-guardiao/integracao.py`; Django usa adaptador | Adaptar             | inventory/django             | Sem ovo ≠ alergia; cereal específico                                  | Validado: T_G/T_D                                | Reusar mapa canônico, recusar desconhecidos                                                      |
| G09 | Políticas manuais e veto prevalente                            | `carregar_politicas_aprovadas`, `PoliticaAprovadaGuardiao`                                           | Somente versão confiável do servidor                   | Regras locais cadastro                          | G1 `data/matriz_politicas_guardiao.csv`              | Adaptar             | inventory                    | Colunas, revisão, IDs, duplicatas e veto                              | Validado: T_G/T_D                                | Não aceitar CSV/aprovação no HTTP                                                                |
| G10 | Guardião → entrada canônica                                    | `entrada_planejador_do_guardiao`                                                                     | Somente resultado permitido com política compatível    | Validação schema + `avaliar_cadastro`           | G1 `integracao.py`, Django                           | Adaptar             | inventory/django             | Bloqueado/inconclusivo não cria sessão/plano                          | Validado: T_G/T_D                                | API somente Django                                                                               |
| G11 | Ficha estruturada estrita e caminho seguro                     | `ler_bloco_ficha`, `_campos_da_ficha`                                                                | Falhar em bloco, revisão ou caminho inválido           | Ausente                                         | G1 `integracao.py`                                   | Adaptar             | inventory                    | Campo repetido/desconhecido, JSON inválido, traversal                 | Validado: T_G/T_D                                | Só ficha indicada por política server                                                            |
| G12 | Regras de fichas aprovadas                                     | `_campos_da_ficha`                                                                                   | Interseção e exclusões determinísticas                 | Ausente                                         | G1 + contrato Planejador                             | Adaptar             | inventory/planner            | Ficha ausente/sem bloco/sem revisão/incompatível                      | Validado: T_G/T_D                                | Dados reais não possuem coluna Ficha aprovada; fixtures não são política real                    |
| G13 | Consulta sem cadastro inteiro                                  | `analisar_cadastro`                                                                                  | Enviar só categoria e declaração                       | Provedor opcional atual                         | Porta injetável G1                                   | Adaptar             | inventory                    | Nome/medidas não constam na consulta                                  | Validado: T_G/T_D                                | Minimização de dados pessoais                                                                    |
| G14 | Texto/modelo/fontes/recusa/citação                             | `RespostaNutripediaGuardiao`, `ReferenciaFonte`                                                      | Evidência preservada e distinta de regra               | Nutripédia histórica                            | G1 contratos e Nutripédia                            | Adaptar             | inventory                    | Serialização de fontes e recusa                                       | Validado: T_G/T_D                                | Provedor não decide autorização                                                                  |
| G15 | Falhas RAG/provedor/extração                                   | `analisar_cadastro`                                                                                  | Estado explícito sem liberação indevida                | Exceções e avisos atuais                        | G1 + Django                                          | Adaptar             | inventory/django             | Sem chave, falha, sem fonte, recusa, resultado inválido               | Validado: T_G/T_D                                | Modelos simulados nos testes                                                                     |
| G16 | Extração estruturada e IDs fechados                            | `ExtratorPoliticaOpenAI`, `_fontes_referenciadas`                                                    | Sugestões apenas; índices de fontes válidos            | Provedor Planejador independente                | G1 `guardiao_llm.py`                                 | Adaptar             | inventory                    | Índice inexistente/ID inválido/saída ausente                          | Validado: T_G/T_D                                | Não confundir referência com adequação clínica                                                   |
| P01 | IDs adicionais                                                 | `recommendation/restricoes.py:RESTRICAO`                                                             | sem_ovo e alergias gergelim/trigo/centeio/cevada/aveia | Restrições atuais                               | `restricoes_alimentares.py` e schema atual           | Adaptar             | planner/coordenador          | Testes restrições origem e fail-closed atuais                         | Validado: T_PL                                   | Não sobrescrever proteção atual de dados desconhecidos                                           |
| P02 | Exclusão alimento/critérios                                    | `avaliador.py`, `test_preferencias.py`, `test_faixas_e_criterios.py`                                 | Valer na geração, avaliação e trocas                   | Trava determinística                            | Validador/montador/avaliador atuais                  | Adaptar             | planner                      | Vetos em geração/substitutos/troca; sem opções seguras                | Validado: T_PL                                   | Preferência flexível não enfraquece veto                                                         |
| P03 | Faixas de macros                                               | `dri.py`, `montador.py`, `test_faixas_e_criterios.py`                                                | Interseção, rejeição incompatíveis, pós-arredondamento | Metas flexíveis e solver atual                  | `faixas_nutricionais.py`, solver atual               | Adaptar             | planner                      | Hard bounds em todo nível de relaxamento e troca                      | Validado: T_PL                                   | Faixa obrigatória nunca relaxa                                                                   |
| P04 | Evitar alimento e ver menos                                    | `planejador.evitar_alimento`, `preferir_menos`                                                       | Veto explícito vs penalidade limitada                  | Bandit atual                                    | Métodos atuais + ferramentas e conversa              | Adaptar             | planner                      | Geração futura, trocas e limite da penalidade                         | Validado: T_PL                                   | Guardião prevalece sobre preferências                                                            |
| P05 | Persistência/restauração preferências                          | `test_preferencias.py`                                                                               | Aprendizado e preferências retornam                    | `memory.py`, `sessao.py`                        | Snapshots atuais compatíveis                         | Adaptar             | planner                      | Round-trip e snapshot legado                                          | Validado: T_PL                                   | Não substituir mecanismo de sessão atual                                                         |
| P06 | Invalidar opções/confirmações                                  | Fluxo origem sem mesma garantia de sessão atual                                                      | Mutação cancela opções/ações anteriores                | `state.py`, `dialogo/confirmacoes.py`           | Mesmos módulos                                       | Adaptar             | planner                      | Confirmação antiga não reaplica alimento vetado                       | Validado: T_PL                                   | Revisão da sessão vincula ação ao estado                                                         |
| P07 | PAL contínuo e 3/5 refeições                                   | `dri.py`, `planejador.py` origem                                                                     | Preservar comportamento atual                          | `metas_dri`, programação/refeições atuais       | Planejador atual                                     | Reutilizar          | planner                      | Baseline e regressão nutricionista/contrato                           | Validado: T_PL                                   | Não reimportar comportamento já implementado                                                     |
| P08 | Ferro/B12, bem-estar e diversidade                             | módulos origem e testes variedade                                                                    | Preservar avanços da base                              | Solver, pontuador, seletor atuais               | Planejador atual                                     | Reutilizar          | planner                      | Baseline 289 testes e regressão completa                              | Validado: T_PL                                   | Sem exigência de pratos idênticos entre algoritmos                                               |
| N01 | BM25/vetor/RRF, Gemini e recusa                                | origem `tools/nutripedia/busca.py`, `resposta.py`                                                    | Mesma busca híbrida e fontes                           | Nutripédia histórica reaproveitada              | G1 `nutripedia/`                                     | Reutilizar/Adaptar  | inventory                    | Testes Nutripédia existentes portados                                 | Validado: T_G                                    | Pacote antigo removido; referência no ZIP e runtime em G1                                        |
| N02 | Markdown por seção                                             | `trechos.ler_fichas`                                                                                 | Título/seção; excluir Fontes e cabeçalho               | Leitura PDF atual                               | G1 `nutripedia/trechos.py`                           | Adaptar             | inventory                    | Seção, conteúdo e ficha sem PDF                                       | Validado: T_G                                    | Fichas são evidência, não aprovação                                                              |
| N03 | Atualização correta do índice                                  | `_arquivos_de_origem`, `carregar_ou_criar_indice`                                                    | Hash bytes + versão/modelo                             | Fingerprint defeituoso origem                   | G1 Nutripédia                                        | Substituir          | inventory                    | Mesmo tamanho, PDF trocado, adição/remoção, modelo alterado           | Validado: T_G                                    | Nome/tamanho não identificam conteúdo                                                            |
| D01 | 50 fichas: 10 alergias, 7 intolerâncias, 25 doenças, 8 estilos | `agents/data/nutripedia/fichas/**`                                                                   | Preservar conteúdo integral                            | Ausente no produto                              | G1 dados + ZIP histórico                             | Adaptar/Arquivar    | inventory/coordenador        | Manifesto SHA-256 e testes leitura                                    | Validado: T_G/T_ARQ                              | Sem revisão nutricional; não promoção automática                                                 |
| D02 | 66 políticas: 43 ATENDE e 23 NAO_ATENDE                        | matriz origem; todas rotuladas APROVADA                                                              | Preservar proveniência e decisões registradas          | Regras Django locais                            | G1 dados + ZIP                                       | Adaptar             | inventory                    | Parser e integração determinística                                    | Validado: T_G/T_ARQ                              | Preservar rótulos históricos não comprova revisão clínica                                        |
| D03 | Despensa CSV                                                   | `recommendation/.../dados/despensa.csv`                                                              | Paridade por chave e coluna                            | `agent-planejador/data/despensa.csv`            | Arquivo atual                                        | Reutilizar          | coordenador                  | Auditoria 6.131 chaves, zero diferenças                               | Validado: T_CAT/T_ARQ                            | Ambos commits comparados por conteúdo                                                            |
| D04 | TBCA/SOM                                                       | `dados/tbca_som.csv`, `som_tbca.npz`                                                                 | Preservar artefatos atuais                             | Mesmos blobs na base                            | Dados atuais                                         | Reutilizar          | coordenador                  | Manifesto e hashes; 2.556 linhas TBCA                                 | Validado: T_CAT/T_ARQ                            | Byte-idênticos; sem reimportação                                                                 |
| D05 | PostgreSQL × CSV                                               | fixture e `foods.despensa.carregar_despensa` atuais                                                  | Paridade semântica por chave/coluna                    | 6.131 chaves no fixture                         | Fixture atual e adaptador Django                     | Adaptar             | coordenador                  | Auditoria offline + leitura PG descartável                            | Validado: T_CAT/T_ARQ                            | Fixture corrigido em C0478A; somente vírgula final difere do CSV; leitura PG idêntica ao fixture |
| H01 | HTTP, JWT e titularidade                                       | FastAPI/TS origem                                                                                    | Fluxos no Django existente                             | `planning/application.py`, views e repositórios | Mesmos módulos Django                                | Substituir          | django                       | Anônimo/expirado/outro titular/contratos inválidos                    | Validado: T_D                                    | Não restaurar serviços legados                                                                   |
| H02 | Cifragem, expiração e concorrência                             | Fluxo legado não equivale ao atual                                                                   | Preservar controles atuais                             | `crypto.py`, CAS e sessões 24h                  | Repositórios atuais                                  | Reutilizar/Adaptar  | django                       | Snapshot cifrado, expirado, conflito e rollback                       | Validado: T_D                                    | LLM fora de transação                                                                            |
| H03 | Perfil alterado invalida dias/sessões                          | Lacuna confirmada na base `daily_service`                                                            | Dia desatualizado não opera; sessão antiga não salva   | Apenas flag precisa_revalidacao                 | Serviço/repositório Django                           | Adaptar             | django                       | Corrida após leitura, CAS e sessão em voo                             | Validado: T_D                                    | Corrige lacuna encontrada, preservando autorização                                               |
| E01 | Avaliação Guardião e expectativas                              | `evals/guardiao/**` e planilha sanitizada                                                            | Preservar referência sem autorizar política            | Ausente                                         | G1 avaliação + ZIP                                   | Adaptar/Arquivar    | inventory/coordenador        | Teste avaliação não altera campos manuais                             | Validado: T_G/T_ARQ                              | Relatório histórico não mede migração atual                                                      |
| E02 | Perguntas/avaliação Nutripédia                                 | `evals/nutripedia/**`                                                                                | Preservar perguntas e critérios                        | Implementação histórica removida pelo usuário   | ZIP histórico                                        | Arquivar            | coordenador                  | Manifesto de conteúdo                                                 | Validado: T_ARQ/T_DOC                            | Remoção preservada; perguntas e avaliação originais permanecem verificáveis no arquivo histórico |
| A01 | Protótipos HTML/notebooks/servidores                           | `agents/prototipos/**`, `montador-agent/**`                                                          | Referência histórica, sem reativar servidor            | Conversa Python e Django atuais                 | ZIP histórico e implementação atual                  | Arquivar/Substituir | coordenador                  | Integridade ZIP; busca de imports/serviços                            | Validado: T_ARQ/T_DOC                            | Transporte legado incompatível com arquitetura requerida                                         |
| A02 | Streamlit, fluxo completo e fixtures FastAPI                   | `apps/ai-api/demo/**`, scripts, tests/dados                                                          | Cenários reaproveitados, HTTP Django                   | Testes atuais e G1                              | Testes G1/Django + ZIP histórico                     | Adaptar/Arquivar    | django/inventory/coordenador | Fluxos permitidos/bloqueados/pendentes e fonte inválida               | Validado: T_ARQ/T_DOC                            | Demo antiga não é produto atual                                                                  |
| A03 | Relatório PDF e contratos antigos                              | `docs/relatorio-guardiao-planejador.pdf`, `agents/docs/**`                                           | Histórico integral, divergências explícitas            | `docs/architecture.md`                          | ZIP histórico, docs G1 e arquitetura atual           | Arquivar/Adaptar    | coordenador/inventory        | Hashes e links                                                        | Validado: T_ARQ/T_DOC                            | README origem contém afirmações futuras já implementadas e políticas contraditórias              |
| A04 | Contexto operacional/documental da origem                      | README, arquitetura, .gitignore, package.json e infra (ambiente, Compose, Dockerfile, README e seed) | Preservar referência sem restaurar serviços antigos    | Configuração e arquitetura Django da base       | Arquivos atuais e ZIP histórico                      | Substituir/Arquivar | coordenador                  | T_ARQ, T_IMG, T_CAT, T_DOC                                            | Validado: T_ARQ/T_IMG/T_CAT/T_DOC                | Nove arquivos adicionais de contexto; fixture legado não substitui catálogo PostgreSQL atual     |

## Validação e limites

Os baselines foram executados antes da implementação na árvore limpa: 289 testes
do Planejador e 30 testes Django relevantes em PostgreSQL. O ambiente Python
editável da árvore conflitada não foi usado como fonte canônica. O baseline Django
usou uma extração do commit base e um namespace explicitamente vinculado a ela.

| Evidência | Comando/escopo                                                                                                                                                        | Resultado                                                                                          |
| --------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------- |
| T_PL      | `python -m pytest packages/agents/agent-planejador/tests -q --tb=short`                                                                                               | 384 passaram, incluindo 48 casos portados de preferências/faixas e regressão atual                 |
| T_G       | `python -m pytest packages/agents/agent-guardiao/tests -q --tb=short`                                                                                                 | 135 passaram; sem provedores reais                                                                 |
| T_D       | `manage.py test` nos módulos planning_api, planning_cadastro, planning_storage, planning_metadata, planning_command, daily_planning_api, despensa e planning_guardiao | 61 passaram em PostgreSQL descartável, incluindo concorrência, titularidade e invalidação          |
| T_CAT     | `python scripts/audit_guardiao_migration.py --postgres`                                                                                                               | 6.131 chaves na origem, CSV atual, fixture e leitura real do adaptador; nenhuma adição/remoção     |
| T_ARQ     | Manifesto e ZIP histórico                                                                                                                                             | 173 arquivos preservados integralmente, com blob Git e SHA-256; destinos atuais verificados        |
| T_IMG     | `docker build --target api -t ratatouille-guardiao-migration:validation -f infra/docker/Dockerfile .` e import na imagem                                              | Imagem construída; wheel contém 50 fichas, 66 políticas e contrato de 13 ferramentas               |
| T_DOC     | Links dos nove documentos atuais, compilação dos Python alterados, `git diff --check`, `docker compose ... config --quiet`                                            | Sem links atuais quebrados, erros de sintaxe, whitespace inválido ou configuração Compose inválida |
| T_REV     | Revisão independente `security-audit` + `architect-review`                                                                                                            | Aprovada após correções; 518 testes independentes + 1 teste focal final; ZIP conferido por SHA-256 |

Os testes usam dados sintéticos ou catálogo versionado e datas fixas, incluindo
2026-12-09 nos testes portados, com chave da pessoa e aleatoriedade determinísticas.
Comparam propriedades, não identidade de pratos. A comparação de catálogo não usa
aleatoriedade. JSONs de auditoria em `docs/migration-guardiao/` registram as células
comparadas. A infraestrutura de teste foi um PostgreSQL 17 isolado, sem ler
`infra/.env` nem alterar bancos existentes. As suites Python rodaram em ambiente
virtual externo com Python 3.14. A imagem usa o Python 3.14 do Dockerfile existente.

## Diferenças deliberadas e correções de integração

- O peso máximo de 300 kg do Django foi preservado, ampliando o limite estrutural
  de 250 kg da origem; o IMC continua aplicado sem arredondamento anterior.
- A matriz de 66 políticas da origem substitui os mapas clínicos divergentes do
  adaptador Django. Por exemplo, gota, dislipidemia, diverticulose, esteatose e SII
  têm veto nessa matriz; cálculo renal, anemia e celíaca têm políticas aprovadas.
  Os rótulos APROVADA históricos foram preservados, não criados por esta migração.
  A matriz distribuída é usada pelo servidor; isso não comprova revisão clínica.
- Sugestões ATENDE nunca removem pendência nem criam regra operacional. Sugestões
  negativas/inconclusivas mantêm pendência mesmo com política permissiva. RAG
  opcional indisponível não revoga por si só uma política aprovada já suficiente;
  ausência de regra obrigatória continua bloqueada. Falha de inicialização de RAG
  explicitamente habilitado retorna indisponibilidade.
- A meta atual de 15% de proteína foi preservada. Faixas cujos mínimos somados
  a essa meta excedem 100% são recusadas; não se reproduz o alvo de 105% possível
  na origem. O solver pode encontrar pratos válidos onde o antigo não encontrava;
  o teste portado verifica as faixas estritas ou ausência explícita de opções.
- Snapshots legados sem hash de perfil preservam aprendizado, data e histórico,
  mas invalidam opções e confirmações com aviso. Snapshots novos rejeitam perfil
  incompatível e preservam a revisão monotônica de preferências.
- Preferências confirmadas na sessão ativa são salvas no perfil; dias antigos e
  outras sessões são invalidados. A geração seguinte e novas sessões explícitas
  herdam essas preferências. Sessões independentes sem perfil têm estado próprio.
- O perfil registra o hash da matriz e das fichas. Alterações do corpus de políticas
  exigem reenviar o cadastro e regenerar os dias; análises legadas sem hash também
  são recusadas. Chamadas ao provedor permanecem fora de transações de banco.
- O fixture tinha ferro de C0478A igual a 907 mg; ambos os CSVs canônicos registram
  3,17 mg. Foi corrigido apenas o registro `api.alimentonutriente` de PK 34575 no
  fixture, refletido em duas chaves da despensa. Nenhum banco existente foi corrigido
  automaticamente. A descrição PostgreSQL adiciona uma vírgula final em todas as
  6.131 chaves: diferença de representação preservada e registrada por célula.
- A revisão independente encontrou perda das preferências ao criar sessão explícita
  e fallback perigoso de diretórios com variáveis vazias. Ambos foram reproduzidos
  por teste falhando e corrigidos. O fallback agora preserva o corpus distribuído;
  não indexa Markdown da raiz como efeito de `infra/.env.example` vazio.
- A regressão encontrou a ordem do enum JSON fora do registro canônico e o prompt
  excedendo um limite de histórico de teste. O schema foi sincronizado e o prompt
  condensado, preservando limites e confirmações. Um teste de cifragem procurava
  o texto curto `Ana` em bytes aleatórios Base64 e falhou por coincidência; passou
  a verificar exposição de campo JSON, mantendo testes de cifra, contexto e titular.

## Conteúdo preservado, arquivo histórico e limites

Todas as entradas relevantes possuem destino atual ou membro verificável no
[arquivo histórico](archive/README.md). Nada foi descartado silenciosamente.
READMEs e contratos antigos com semântica divergente têm aviso de referência
histórica; seu texto original e seus links originais permanecem preservados no ZIP.
O manifesto registra transformação de código sem exigir igualdade byte a byte
com o destino adaptado; o ZIP sempre exige igualdade integral com o commit.

A revisão independente teve uma interrupção por limite de uso, foi retomada e
concluída. Seus achados foram corrigidos pelo coordenador e verificados novamente.
Ela não executou Django com banco nem provedores reais; os resultados PostgreSQL
foram executados pelo responsável Django e pelo coordenador.

Não foram executados provedores pagos, embeddings pesados ou validação clínica.
RAG e modelos reais permanecem opt-in, cobertos aqui por simuladores determinísticos.
Web-app, worker e rede neural permanecem fora deste escopo e não foram anunciados
como integrados. Não houve push, publicação, migração de banco real ou alteração
da tentativa de merge na árvore original durante o inventário e a implementação isolada.
A consolidação posterior foi autorizada pelo usuário e está registrada separadamente.
