# Adaptador LLM do Planejador

O pacote `@ratatouille/montador-agent` usa o AI SDK para escolher ferramentas e
explicar seus resultados. O motor canônico continua em
[`../agents/agent-planejador/`](../agents/agent-planejador/README.md), em Python.

Fluxo atual: conversa → ferramentas TypeScript → `ClienteMontador` → FastAPI
temporária → `ExecutorPlanejador` → ferramentas determinísticas. O modelo não
calcula nutrientes nem modifica restrições. A porta `ClienteMontador` permite
substituir FastAPI pela API Django sem alterar a orquestração da LLM.

`src/agente.ts` contém as instruções e o limite de passos; `src/ferramentas.ts`
define os argumentos permitidos; `src/cliente.ts` adapta HTTP; `src/modelo.ts`
configura o provedor OpenAI (`gpt-4o-mini`). O pacote deve rodar no servidor ou
no terminal, com a chave em `infra/.env`, nunca no navegador.

## Executar e validar

Instalação, catálogo e inicialização estão no
[guia de infraestrutura](../../infra/README.md#montador-llm-e-fastapi-temporária).
Pela raiz, com a API local já iniciada:

```powershell
pnpm montador:conversa
pnpm --filter @ratatouille/montador-agent typecheck
pnpm --filter @ratatouille/montador-agent test
```

Os testes usam um modelo simulado, sem chave e sem consumo de API. Eles verificam
a seleção das ferramentas, validação dos argumentos, entrega dos avisos, erros
e limite de passos; não provam a fidelidade de respostas de uma LLM real.
