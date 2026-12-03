# Modelos

Não há cliente LLM ou embeddings no Planejador. LinUCB e SOM implementados ficam
em `tools/personalizacao_ml`; pesos SOM ficam em `data/`.

Uma futura integração deverá adaptar um provedor a chamadas de ferramentas do
ExecutorPlanejador, com tentativas limitadas e saída estruturada. Chaves ficam no
servidor e em `infra/.env`. Não importar ferramentas RAG de `example` implicitamente.
