# Planejador unificado em Python

Data: 2026-12-04. Decisão autorizada pelo usuário: portar a camada LLM para
Python e centralizar sua implementação em `packages/agents/agent-planejador/`.
Complexidade DEEP, por alteração de linguagem e fronteiras de integração.

## Requisitos

- Conversa, ferramentas, modelo, prompts e API temporária pertencem ao mesmo pacote.
- A conversa chama o executor determinístico diretamente, sem depender de HTTP.
- Preservar PAL, idade mínima de 18, avisos, restrições, SOM e memória LinUCB.
- Preservar as operações HTTP existentes para a transição futura para Django.
- A LLM solicita ferramentas registradas, com argumentos validados em Python.
- Conversas preservam histórico, retornam erros de ferramentas ao modelo e têm
  limite de etapas. O perfil completo e o estado LinUCB não são enviados ao modelo.
- O provedor continua OpenAI, com segredo no ambiente, sem chamadas pagas nos testes.
- Remover o pacote TypeScript e suas dependências, comandos e CI obsoletos.

## Aceitação

Testar a conversa com modelo simulado e motor real; cobrir argumentos inválidos,
avisos, ausência de opções, erros, limite de etapas e histórico. Testar a tradução
do SDK no transporte HTTP simulado, a API temporária, CLI e pacote distribuído.
O catálogo completo ausente e a validação clínica permanecem fora do escopo.
