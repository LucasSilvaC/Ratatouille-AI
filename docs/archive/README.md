# Referência histórica Guardião/RAG

`guardiao-4cc7aaf.zip` preserva os 173 arquivos relevantes da origem funcional
`4cc7aaf7a0d256556ac5d607b84606fd5805424d`: agentes, fichas, avaliações,
recommendation, transportes antigos, demos, testes e relatório PDF. Os membros
conservam caminhos e bytes do commit; não representam serviços atuais.

O [manifesto](../migration-guardiao/content-manifest.json) identifica blob Git,
SHA-256, tamanho, destino atual e ação por arquivo. O arquivo ZIP tem SHA-256
`c25900de879109a01f1a415c344ae1afba58dedbdd158e8ec2f3ee0defb1fca4`.
Sua integridade é verificada por `python scripts/audit_guardiao_migration.py`.

A [matriz semântica](../migration-guardiao.md) explica quais capacidades foram
reutilizadas, adaptadas ou substituídas. Transportes FastAPI/TypeScript, notebooks,
Streamlit e servidores de protótipo permanecem referências históricas. Não foram
restaurados como aplicações executáveis do monorepo.
