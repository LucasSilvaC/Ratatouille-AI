# Planejador: contratos e execução confiável

Data: 2026-12-06. Complexidade DEEP; SDD full.

Autorização: solicitação do usuário para refatorar com subagentes, abstrações,
menos condicionais, contratos claros e correção dos achados da revisão.
Preservar alterações locais da centralização Python (spec 012).

## Critérios de aceitação

1. Informação ausente/inválida de restrição baseada em coluna nunca aprova candidato.
2. Resultado da conversa expõe dados de ferramentas e avisos independentemente do texto LLM.
3. Alterações solicitadas pela LLM exigem confirmação estruturada do consumidor.
4. Histórico limitado por tamanho, mantendo mensagens de ferramenta válidas.
5. Entrada/saída e erros documentados, com schemas e execução local sem LLM.
6. Imports e operações determinísticas existentes continuam compatíveis.

Não inclui Django, integração web, persistência, catálogo de produção ou validação clínica.
Texto livre LLM não terá garantia semântica: consumidores devem apresentar dados e avisos canônicos.
