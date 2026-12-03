# Agentes do RatatouilleAI

Cada agente ou exemplo mantém seu projeto Python independente nesta pasta:

```text
packages/agents/
  agent-planejador/   # agente Planejador, ferramentas, dados, testes e documentação
  example/            # Nutripédia e conteúdo anterior, isolados como exemplos
```

- [Planejador: instalação, execução e testes](agent-planejador/README.md)
- [Exemplos anteriores e Nutripédia](example/README.md)

O Planejador usa ferramentas determinísticas, sem LLM. O catálogo `despensa.csv`
continua ausente. Configurações de ambiente e serviços permanecem em `infra/`.
