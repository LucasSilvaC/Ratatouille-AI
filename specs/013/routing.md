# Rota de execução

DEEP: contratos públicos e regras determinísticas de segurança, com SDD full.
Entrada: solicitação direta de refatoração e achados da revisão anterior.
Decisões aprovadas pela solicitação: um pacote Python, execução simples,
contratos explícitos e correção dos achados. Sem bloqueio de negócio identificado.

Ordem: refinamento → conferência com código/docs → plano → tarefas independentes
→ TDD → integração → revisão arquitetural/segurança → regressão e distribuição.
Subagentes nativos autorizados explicitamente pelo usuário, sem delegação aninhada.

Políticas: Karpathy, Object Calisthenics aplicado pragmaticamente ao Python,
arquitetura, OWASP, gates pré/pós implementação. Skill: TDD Acrux.
Exceção de gate documentada em plan.md: implementar mudanças reversíveis já
solicitadas, preservar interface legada e registrar restrição da conversa.
