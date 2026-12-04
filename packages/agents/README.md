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

O [adaptador LLM TypeScript](../montador-agent/README.md) consulta esse motor pela
[FastAPI temporária](../../apps/ai-api/README.md), usando o executor e as regras
atuais. A futura migração do transporte para Django preservará essas ferramentas.
O web-app ainda não usa essa integração.
