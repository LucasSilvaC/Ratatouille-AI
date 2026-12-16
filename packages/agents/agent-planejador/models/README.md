# Modelos

`base.py` define a porta de modelos usada por `ConversaPlanejador`.
`openai_model.py` implementa essa porta com o SDK Python OpenAI, instalado
opcionalmente pelo extra `[llm]`. O modelo padrão é `gpt-4o-mini`.
LinUCB e SOM implementados ficam
em `tools/personalizacao_ml`; pesos SOM ficam em `data/`.

O orquestrador usa o `ExecutorPlanejador` diretamente, com limite de passos,
argumentos validados e histórico local. O SDK tem timeout de 30 segundos e até
duas tentativas adicionais de rede; chamadas de ferramentas são sequenciais.
O perfil completo e o estado LinUCB não são enviados ao provedor, e `store=False`
é definido nas requisições. Chaves ficam no servidor e em `infra/.env`.
Ferramentas RAG de `example` continuam isoladas.
