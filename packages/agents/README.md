# Agentes do RatatouilleAI

Cada agente ou exemplo mantém seu projeto Python independente nesta pasta:

```text
packages/agents/
  agent-planejador/   # agente Planejador, ferramentas, dados, testes e documentação
  example/            # Nutripédia e conteúdo anterior, isolados como exemplos
```

- [Planejador: instalação, execução e testes](agent-planejador/README.md)
- [Exemplos anteriores e Nutripédia](example/README.md)

O Planejador usa ferramentas determinísticas e uma camada LLM opcional em Python.
O catálogo `despensa.csv` acompanha o pacote em `data/`, com ferro e vitamina B12.
Configurações de ambiente e serviços permanecem em `infra/`.

A conversa, o provedor e os prompts ficam no pacote do Planejador. A conversa usa
o executor diretamente, sem HTTP interno. A [API Django](../../apps/api/README.md#planejador-http)
expõe ferramentas, conversa e confirmações, com autenticação e persistência de
sessões cifradas. O web-app ainda não usa essa integração.
