# Clientes de LLM

As chaves ficam no ambiente do backend ou em `infra/.env`, nunca no navegador.

O extrator do Guardião está em `agents/guardiao_llm.py`: usa a API OpenAI e
`gpt-6-luna` para criar uma sugestão estruturada com referências da Nutripédia. A saída é
um rascunho pendente de avaliação; não é aplicada às decisões determinísticas. O cliente é
carregado sob demanda e sua dependência opcional é instalada com `.[openai]`.
