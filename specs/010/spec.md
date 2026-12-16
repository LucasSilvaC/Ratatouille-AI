# Planejador como agente principal

Data: 2026-12-03. Escopo autorizado pelas duas mensagens do usuário: separar todo
o conteúdo anterior de agents em example e iniciar o Planejador com a recomendação
existente. Complexidade DEEP; SDD full, execução sequencial.

## Requisitos e aceitação

1. Preservar a Nutripédia, protótipos, avaliações e documentação como exemplos isolados.
2. Disponibilizar o Planejador como agente principal, sem depender de um modelo de linguagem.
3. Preservar metas, restrições, opções, escolhas, estado, variedade e substituições existentes.
4. Separar coordenação do agente das ferramentas nutricionais e de personalização.
5. Preparar execução de ferramentas explícitas com entradas estruturadas, sem execução livre.
6. Preservar imports antigos por compatibilidade, sem duplicar algoritmos.
7. Documentar instalação, uso e pontos futuros de extensão, distinguindo implementação de planejamento.

## Limites e evidências

Sem integração web/API/worker, persistência, novos serviços, LLM ou validação clínica.
O arquivo despensa.csv já está ausente: baseline de recommendation com 46 testes
aprovados, 18 falhas e 11 erros; Nutripédia com 24 aprovados. Testes novos usarão
despensa controlada, sem inventar um catálogo de produção.
