# API temporária do Planejador

Adaptador FastAPI local para o agente LLM em
[`packages/montador-agent`](../../packages/montador-agent/README.md).
Importa o motor canônico de `packages/agents/agent-planejador/` e usa seu
`ExecutorPlanejador` para validar e executar as ferramentas. Não possui uma
cópia do motor. A substituição por Django está prevista; as regras nutricionais
e o cliente LLM permanecem independentes do framework HTTP.

## Contrato

`POST /montador/sessoes` recebe `entrada`, `data`, `chave_pessoa` e
`estado_bandit` opcionais. O perfil segue o
[schema do Planejador](../../packages/agents/agent-planejador/data/entrada_planejador.schema.json).
Idade mínima: 18 anos. Com PAL contínuo, o padrão é Anjos; sem PAL, EER 2023.

Para uma sessão criada, `POST /montador/sessoes/{id}/` aceita as tarefas
`opcoes`, `dia`, `substitutos`, `trocar`, `escolher`, `explicar` e `novo-dia`.
`GET /montador/sessoes/{id}/estado` exporta apenas as preferências LinUCB.
`GET /health` informa disponibilidade do processo. O OpenAPI é servido em `/docs`.
Perfis/argumentos inválidos retornam 422, sessões ausentes 404 e falta de catálogo 503. Opções sem candidatos permitidos retornam `sem_opcoes_seguras=true`, com
motivo e lista vazia; alergias e restrições não são relaxadas.

As consultas de opções, dia, substitutos e trocas devolvem `avisos` do Guardião
e `avisos_metas` da calculadora. O aviso de contaminação cruzada não constitui
garantia de segurança clínica.

## Operação local

Siga o [guia central](../../infra/README.md#montador-llm-e-fastapi-temporária).
Sessões ficam em memória, limitadas por `AI_API_MAX_SESSOES` (500 por padrão);
ao atingir o limite, a mais antiga é descartada. Reiniciar o processo perde as
sessões. As chamadas ao motor são serializadas em um único processo.

Não há autenticação, autorização por usuário ou integração ao web-app.
O comando de desenvolvimento publica somente em `127.0.0.1`; não expor esse
adaptador na rede. Telemetria nativa e logs de acesso ficam desativados no fluxo
local. Persistência, identidade e controle de acesso caberão à integração Django.

```powershell
python -m pytest apps/ai-api/tests
```

Os testes usam uma despensa reduzida de alimentos reais da TBCA, injetada apenas
nos testes. Nenhum catálogo fictício é usado como fallback em produção.
