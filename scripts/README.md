# Automação do monorepo

Diretório reservado para automações de manutenção e geração, como exportar OpenAPI e
gerar o cliente TypeScript. Não coloque aqui configuração de ambiente, Compose, setup
ou inicialização de serviços; esse fluxo é centralizado em [`infra/`](../infra/README.md).

Os comandos de desenvolvimento, banco, testes e build são atalhos no `package.json`
da raiz. A lógica de ambiente e Compose fica em `infra/scripts/`.

`python scripts/audit_guardiao_migration.py` compara os catálogos dos commits
registrados na [matriz de migração](../docs/migration-guardiao.md), confere o
fixture PostgreSQL e gera manifesto SHA-256 e arquivo histórico integral. Não
acessa banco, provedor ou configuração local. O manifesto registra destinos
previstos; a matriz registra a validação semântica de cada capacidade.
