# Validação da migração Django

Data: 2026-12-06. Base: árvore local sobre HEAD, preservando alterações anteriores
das specs 012/013. Não houve commits, deploy ou migração em banco operacional.

## Contexto e execução

Fluxo Acrux: triage/guardrails/policy-loading; refinamento, esclarecimento e
roteamento; engineering-principles, karpathy-coding-rules, architecture-guidelines
e validação; TDD; revisões de segurança e arquitetura. Três subagentes nativos
autorizados: snapshots, HTTP, infraestrutura. Integração pelo agente principal.

`npm run validate:changed` não existe neste repositório. Foi tentado e falhou
por script ausente. Fallback: comandos efetivos de cada pacote e `pnpm check`.
Não foi inferido sucesso desse comando genérico do harness.

## Evidências

- Baseline Django: 98 testes aprovados antes da implementação do serviço.
- Pacote Python: 236 aprovados, 30 dependentes do CSV ausente desmarcados.
  Comando: `python -m pytest packages/agents/agent-planejador/tests -m "not catalogo"`.
- Django final: 117 testes aprovados com PostgreSQL 18 descartável, incluindo
  questionário, contas, catálogo, migração, 12 testes HTTP e oito de armazenamento.
  Comando equivalente: `python apps/api/manage.py test apps.tests --noinput`.
  Um runner temporário fora do repositório configurou porta 55439, credenciais
  descartáveis, bancos de teste distintos e chave RSA pública gerada em memória.
- TDD red/green: snapshots/continuidade aleatória; fachada restaurada; HTTP;
  throttle geral/LLM; exclusão de ciphertext ilegível; precisão do catálogo;
  consulta de metas sem cancelar confirmação pendente.
- Concorrência real em PostgreSQL com duas threads/modelos simulados: exatamente
  um commit, outro recebe conflito; nenhuma transação aberta na chamada externa.
- `pnpm check`: formatação, lint, tipos, 45 testes web e build aprovados.
- `makemigrations --check --dry-run`: nenhuma alteração pendente.
- `spectacular --validate --fail-on-warn`: aprovado sem avisos.
- Compilação Python dos arquivos novos: aprovada.
- `uv lock --check`, build wheel/sdist e Compose `config --quiet`: aprovados.
- Docker target API final, Python 3.14: build e imports Django/agente/OpenAI
  aprovados; `find_spec('fastapi') is None`.
- Smoke com fixture completo no banco descartável: 217.810 objetos carregados,
  6.131 linhas na despensa. Criar sessão → gerar dia → restaurar → gerar almoço
  → escolher → excluir aprovado, com perfil sintético e restrição de leite.
  Ciphertext após gerar dia: 5.581.072 bytes, abaixo do limite de 32 MiB.
- Snapshot da fixture reduzida de dia caiu de 488.122 para 51.750 bytes após
  remover caches recomputáveis; estado do gerador aleatório preservado.
- `git diff --check`: aprovado; somente avisos locais de CRLF preexistentes.

## Revisão e limitações

Revisão independente não encontrou bloqueador crítico de titularidade, CAS ou
cifragem. Dois achados importantes foram corrigidos e retestados: exclusão sem
decifrar o payload e throttle nas operações determinísticas.

Perfil, catálogo e estado são snapshots cifrados vinculados a UUID/titular.
A chave deriva da SECRET_KEY com HKDF e propósito próprio; AES-GCM autentica o
contexto. Não utiliza pickle, credenciais de decifragem KMS ou questionário.
Rotação da SECRET_KEY exige recriar/migrar sessões; ainda é possível excluir
sessões ilegíveis por metadados autorizados. TTL fixa de 24h, cota de três sessões
e limite de 32 MiB. A limpeza de expiradas deve ser agendada no ambiente.

Nenhuma chamada real/paga ao provedor foi feita. Texto LLM não teve validação
clínica ou avaliação semântica. A conversa fica desativada por padrão e exige
flag/chave no servidor. Chamadas concorrentes podem gerar custo antes de uma
delas perder no CAS; não há fila nem retry automático da operação de usuário.
Frontend e transformação do cadastro alimentar continuam fora deste escopo.

A migração 0008 é aditiva e foi aplicada somente em banco descartável. O teste
antigo de migração do questionário agora restaura as folhas atuais do grafo,
preservando também a tabela nova para os demais testes.

## Simplificações de 2026-12-07

Escopo STANDARD autorizado com subagentes, preservando os contratos HTTP e o
payload cifrado v1. Alterados `planning/serializers.py`, `planning/application.py`,
testes de contrato e o novo `tests/test_planning_metadata.py`.

- A lista manual de ferramentas do serializer foi removida. O campo deriva de
  `listar_ferramentas()`, a mesma fonte canônica usada pelo executor.
- A consulta de metadados usa entrada/data persistidas e `metas_do_perfil`, sem
  construir Planejador, restaurar opções ou materializar catálogo em DataFrame.
  A leitura/decifragem do payload continua necessária; o formato de armazenamento
  e a cópia imutável do catálogo não foram alterados.
- O teste de inicialização em subprocesso acrescenta uma ferramenta ao catálogo
  antes de importar o transporte e comprova aceitação/enum OpenAPI sincronizados,
  além da recusa de nomes desconhecidos.
- Cinco testes de metadados verificam igualdade de criação/consulta, ausência de
  reconstrução, data/versão após novo_dia, metas/avisos para 18 anos com PAL,
  erro seguro em snapshot incompatível e expiração.
- Revisão independente do subagente não encontrou bug concreto na aplicação;
  complementou as caracterizações sem alterar o serviço.

Validação final: **123 testes Django aprovados em 49,015s**, com PostgreSQL 18
descartável separado do banco operacional. OpenAPI validado com
`spectacular --validate --fail-on-warn`; compilação Python e `git diff --check`
aprovados. Plano/relatório verificados pelo Prettier.

Nenhuma dependência, migração, endpoint ou campo persistido novo. Sem chamadas
ao provedor. Não repetimos build/testes web: a alteração ficou restrita à API
Python, coberta pela regressão completa. O script genérico `validate:changed`
continua ausente; foi usado o fallback de comandos reais já registrado acima.
