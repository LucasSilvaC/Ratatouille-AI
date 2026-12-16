# Plano

Manter um único pacote Python, sem recriar src/ nem reorganização cosmética.
Extrair responsabilidades reais: política de informação de restrições,
histórico de conversa e confirmação de operações, fachada pública de execução.
Karpathy e Object Calisthenics orientam coesão e guard clauses; DTOs e adaptadores
permanecem pragmáticos, sem wrappers de primitivas sem comportamento.

TDD em fatias públicas. Validação T0 lint/parse, T1 regressões novas,
T2 CLI/contratos/SDK simulado/HTTP, T3 suíte do pacote e compatibilidade,
T4 empacotamento e smoke local. Sem chamadas pagas.

Exceção de processo: autorização explícita da solicitação cobre implementação e
delegação nativa Codex; não há migração irreversível. Contratos novos serão aditivos;
confirmação da conversa restringe ações antes automáticas, documentada como mudança.
