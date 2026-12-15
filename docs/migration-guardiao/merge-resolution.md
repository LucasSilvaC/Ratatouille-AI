# Consolidação do merge Guardião/RAG

Em 2026-12-15, a solicitação de resolver o merge substituiu a orientação anterior
de preservá-lo durante o inventário. A branch principal desta execução é
`feat/recommendation-ddd-refactor`, com `HEAD` em
`154ab765fed5f0be78c65f6e62390d965788ebaa` e `MERGE_HEAD` em
`4cc7aaf7a0d256556ac5d607b84606fd5805424d`.

Foram resolvidos os 42 caminhos conflitantes. A árvore principal recebeu os
137 arquivos da migração preparada em `feat/migrate-guardiao-ddd` e quatro
resoluções adicionais baseadas nos arquivos validados dessa worktree.
O Planejador atual e o backend Django foram preservados.

Os arquivos legados que o merge tentava reintroduzir foram retirados do índice:
`apps/ai-api`, `packages/montador-agent`, `packages/recommendation` e as antigas
árvores `packages/agents/{data,docs,evals,example}`. Seus conteúdos relevantes
permanecem no [arquivo histórico](archive/README.md) e nos destinos da
[matriz de migração](migration-guardiao.md).

As remoções locais de `example` e dos placeholders de `neural` foram respeitadas.
O lockfile, os vídeos e a documentação nova em `agent-planejador/docs` não foram
sobrescritos nem incluídos automaticamente na resolução. Parte desses arquivos
continuou recebendo alterações externas durante o trabalho e foi mantida como
estava. Antes das alterações, foram salvos o índice, os metadados do merge e os
arquivos locais modificados em um backup fora do repositório.

A documentação atual e o manifesto foram ajustados à remoção dos pacotes antigos.
O PDF recebido da origem foi classificado como binário em `.gitattributes`,
preservando seus bytes e evitando tratar os offsets internos como whitespace de
código. Nenhuma limpeza recursiva, abort, reset ou descarte da árvore local foi feito.

## Validação da árvore principal

A validação usa um ambiente virtual externo, com os dois pacotes instalados em
modo editável apontando explicitamente para `ratatouille-ai`, e não para a worktree
de migração. As suítes são executadas sem provedores reais; Django usa PostgreSQL
17 descartável e um banco de testes próprio.

Resultados na árvore principal:

- Planejador: `python -m pytest packages/agents/agent-planejador/tests -q --tb=short` — 384 passaram.
- Guardião: `python -m pytest packages/agents/agent-guardiao/tests -q --tb=short` — 135 passaram.
- Django: `manage.py test` nos oito módulos de planejamento, armazenamento, cadastro,
  metadados, comandos, planos diários, despensa e Guardião — 61 passaram em PostgreSQL.
- Auditoria `scripts/audit_guardiao_migration.py --postgres`: 173 conteúdos históricos
  preservados; origem e CSV atual idênticos; fixture e leitura PostgreSQL equivalentes.
- Nenhum marcador de conflito restante ou entrada não resolvida no índice.
- `git diff --cached --check` e `docker compose ... config --quiet` passaram.

O ambiente usa Python 3.14, NumPy 2.5.5 e pandas 3.1.2. Provedores reais e
validação clínica não foram executados. O histórico do merge fica preparado
para um commit local; nenhum commit ou push foi feito nesta etapa.
