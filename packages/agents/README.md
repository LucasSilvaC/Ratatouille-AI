# Agentes do RatatouilleAI

Cada agente ou exemplo mantém seu projeto Python independente nesta pasta:

```text
packages/agents/
  agent-planejador/   # agente Planejador, ferramentas, dados, testes e documentação
  agent-guardiao/     # Guardião, políticas do servidor e Nutripédia RAG opcional
```

- [Planejador: instalação, execução e testes](agent-planejador/README.md)
- [Guardião, políticas e Nutripédia](agent-guardiao/README.md)
- [Referências históricas preservadas](../../docs/archive/README.md)

O Planejador usa ferramentas determinísticas e uma camada LLM opcional em Python.
O catálogo `despensa.csv` acompanha o pacote em `data/`, com ferro e vitamina B12.
Configurações de ambiente e serviços permanecem em `infra/`.

A conversa, o provedor e os prompts ficam no pacote do Planejador. A conversa usa
o executor diretamente, sem HTTP interno. A [API Django](../../apps/api/README.md#planejador-http)
expõe ferramentas, conversa e confirmações, com autenticação e persistência de
sessões cifradas. O web-app ainda não usa essa integração.

O cadastro Django usa o Guardião sem outro servidor HTTP. A análise preserva
evidências e sugestões separadas das regras executáveis; somente políticas
aprovadas e versionadas no servidor liberam regras de saúde. Consulte a
[matriz de migração](../../docs/migration-guardiao.md) para destinos e diferenças
em relação à integração anterior. As fichas históricas não têm validação clínica.
