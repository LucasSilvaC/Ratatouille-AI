# Modelos

Não há cliente LLM ou embeddings no Planejador. LinUCB e SOM implementados ficam
em `tools/personalizacao_ml`; pesos SOM ficam em `data/`.

O provedor LLM está no pacote TypeScript
[`montador-agent`](../../../montador-agent/README.md), com limite de passos e
chamadas estruturadas. Ele usa o `ExecutorPlanejador` pela FastAPI temporária;
o transporte será substituído por Django. Chaves ficam no servidor e em
`infra/.env`. Ferramentas RAG de `example` continuam isoladas.
