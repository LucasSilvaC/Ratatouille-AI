# Planejador na API Django

Data: 2026-12-06. Complexidade HIGH/DEEP. SDD full.

Autorização: o usuário aprovou a proposta de substituir a FastAPI pelo Django
e solicitou implementação com subagentes. A aprovação cobre esta arquitetura
e os contratos incrementais abaixo. Nenhum banco operacional será migrado nesta tarefa.

## Aceitação

1. Django importa o pacote canônico sem HTTP intermediário ou recommendation.
2. Ferramentas, conversa e confirmação são expostas em `/api/planejador/sessoes/`.
3. JWT e titularidade são obrigatórios, inclusive para staff; entradas extras são recusadas.
4. Perfil explícito validado cria sessão. Questionário cifrado e políticas KMS permanecem separados.
5. Sessão persiste cifrada, com opções exibidas, LinUCB, histórico e confirmações; sem pickle.
6. Versão otimista impede gravação concorrente e confirmação duplicada entre processos.
7. Sessão expira em 24h; exclusão da conta remove sessões. Limites de tamanho e quantidade
   limitam armazenamento. Uma rotina remove sessões expiradas.
8. A API retorna dados/avisos canônicos; erros seguem o handler Django sem conteúdo privado.
9. LLM é opt-in no servidor, com limitação por usuário; chamadas não mantêm transação aberta.
10. FastAPI/Uvicorn, comando HTTP antigo e seus testes são substituídos por DRF e testes equivalentes.

Não inclui frontend, leitura/decifragem do cadastro, fila/worker, validação clínica
ou chamadas pagas de avaliação. Snapshots de catálogo são vinculados à sessão para
que alterações no catálogo não mudem silenciosamente uma opção já apresentada.
