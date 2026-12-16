# Validação

Data: 2026-12-06. Base Git: HEAD, com a portabilidade Python da spec 012 já
presente como alterações locais não commitadas. Nenhuma alteração anterior foi
descartada; nenhum commit ou push executado.

## Escopo entregue

- S1: política comum de restrições com rejeição de informação ausente/inválida.
- S2: ClientePlanejador, schemas de pedido/envelope, CLI --contrato/--pedido e guia.
- S3: dialogo separa DTOs, confirmações e histórico; conversa orquestra essas
  responsabilidades, executor oferece validar sem executar. CLI apresenta avisos,
  dados canônicos e confirmação explícita; prompt descreve propostas pendentes.
- S4: revisão independente de arquitetura/segurança sem bloqueadores; reforços
  recomendados de testes incluídos (cópia dos argumentos, poda e overflow de tools).

## Evidências

- Baseline: 195 testes centrais passaram, 30 catalogo não selecionados.
- Final: 236 testes centrais passaram, 30 catalogo não selecionados.
- Compatibilidade recommendation: 1 teste passou, executado separadamente a partir
  de packages/recommendation. Coleta conjunta não resolve o import legado src;
  isso foi resolvido usando o diretório/comando específico do pacote.
- TDD: ausência de coluna e flag booleana, dados/avisos no resultado, confirmação
  externa, configuração do histórico e segunda proposta demonstraram falhas antes
  das respectivas implementações. Fachada teve fatias red/green de pedido/CLI.
- Inclui testes HTTP e SDK com transporte simulado, sem chamada real/paga à LLM.
- Ruff F,E9 dos arquivos alterados: passou. Ruff format aplicado aos módulos novos
  e aos refatorados; Prettier aplicado a README, schemas e specs.
- uv sync --locked --extra dev --extra api --extra llm --python 3.11: passou.
- uv build: sdist e wheel gerados em diretório temporário; import isolado do wheel,
  acesso aos três schemas e dialogo passaram sem carregar OpenAI ou FastAPI.
- git diff --check: passou.

Validação T0–T4 direcionada ao pacote Python. O repositório não define os scripts
validate:changed/validate citados pelo harness; foram usados comandos reais do
projeto. Não houve mudança web ou de dependências e não foi repetido o build web.

## Limitações e achados preexistentes

- Ruff do pacote inteiro reporta 12 F401 em quatro arquivos legados não alterados
  nesta tarefa (test_entrada, test_modulos_avaliador, avaliador_opcoes e
  montador_combinacoes). Alguns imports funcionam como reexports de compatibilidade;
  não foram removidos automaticamente. Lint direcionado passou.
- Catálogo de produção ausente: 30 testes indisponíveis. Fixtures usam TBCA reduzida.
- Aviso de depreciação OpenTelemetry/FastAPI preexistente.
- Schema de saída valida envelope; dados é aberto conforme operação, documentado.
- Texto livre da LLM não tem validação semântica. Consumidores devem exibir dados
  e avisos canônicos; a CLI faz isso. Novas restrições exigem perfil atualizado.
- Confirmação estruturada só na conversa; executor/fachada são interfaces confiáveis
  de aplicação. Não oferecem autenticação. FastAPI continua local e temporária.
- Sessões sequenciais em memória; sem persistência, catálogo novo, integração web
  ou validação clínica. Descarte de histórico não desfaz consultas já realizadas.
