# Instruções para integração LLM

As instruções executadas estão em
[`montador-agent/src/agente.ts`](../../../montador-agent/src/agente.ts).
O adaptador segue estas regras:

- Traduzir solicitações para os schemas do catálogo de ferramentas.
- Usar IDs do catálogo e somente opções realmente exibidas.
- Registrar escolha apenas após manifestação explícita da pessoa.
- Não tratar uma troca como rejeição ou escolha implícita.
- Nunca relaxar alergias/restrições obrigatórias nem substituir validação em código.
- Declarar falta de candidatos e avisos, sem inventar alimentos ou porções.
- Minimizar dados pessoais enviados ao provedor.

O executor permanece determinístico e é a fronteira de execução das ferramentas.
