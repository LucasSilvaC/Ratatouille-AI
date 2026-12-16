# Plano de centralização

Base: `1681333`. [Spec](spec.md). Aprovação de escopo e arquitetura dada na
conversa: centralizar em Python. Execução sequencial, sem delegação.

1. TDD pela porta `ConversaPlanejador`: modelo simulado, executor e despensa reais.
2. Reutilizar os schemas do catálogo; acrescentar explicação de preferências ao
   executor, preservando a fronteira única de execução.
3. Implementar protocolo de modelo e adaptador OpenAI em `models/`, política em
   `prompts/` e conversa em `conversa.py`; serialização JSON compartilhada.
4. Portar o terminal para Python. Mover a implementação FastAPI para `api/http.py`
   e os testes HTTP para o pacote canônico. Manter em `apps/ai-api` apenas a
   indicação documental da mudança, sem projeto Python duplicado.
5. Declarar extras `llm` e `api` no pyproject; incluir código e prompts no wheel.
   Atualizar comandos centrais em infra, lockfiles, documentação e CI.
6. Remover o pacote TypeScript após a paridade dos testes. Validar T0–T3 com
   Python 3.11, regressão, API, CLI e distribuição; T4 instalação congelada pnpm
   e formatação. Não repetir build web sem evidência de impacto de código UI.

Baseline: 162 testes determinísticos e 13 HTTP passam; 30 exigem o catálogo
ausente. Usar SDK instalado para conferir o adaptador, sem requisições reais.

Revisões: arquitetura (motor independente de SDK/FastAPI) e segurança (validação,
segredos, minimização de perfil, limite de execução e API apenas local).
Rota Acrux reutilizada: decisões → spec/plano → TDD → revisão → validação.
Não há novas decisões de negócio em relação à spec 011.
