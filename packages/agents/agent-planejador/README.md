# Agente Planejador

O agente principal é o **Planejador**, migrado de `packages/recommendation`.
Executa ferramentas nutricionais e ML clássico local (LinUCB e SOM), sem LLM.
A Nutripédia e todo o conteúdo anterior estão isolados em
[`../example/`](../example/README.md), como outro pacote Python.

## Estrutura

```text
packages/agents/agent-planejador/
  pyproject.toml
  agent.py       # coordena metas, montagem, avaliação e trocas
  executor.py    # executa somente ferramentas registradas, com JSON Schema
  state.py       # combinações em cache e opções exibidas por sessão
  memory.py      # exportação/restauração das preferências LinUCB
  tools/         # regras nutricionais, geração de cardápio, personalização ML
  models/        # ponto documentado para futuro cliente LLM
  prompts/       # política de instruções para a futura integração
  api/           # contrato de integração; servidor ainda não implementado
  data/          # schema de entrada e artefatos TBCA/SOM
  __main__.py    # CLI JSON
  tests/         # testes do executor e regressão migrada
  scripts/       # treinamento pontual do SOM
```

O código e os recursos ficam diretamente na raiz deste pacote. O setuptools
mapeia essa raiz para `ratatouille_agents.agents.planejador`, preservando os
imports Python e a CLI sem diretórios intermediários. Instale o pacote em modo
editável antes de executar os testes; não é necessário configurar `PYTHONPATH`.

A referência visual foi adaptada ao monorepo: `pyproject.toml` declara as
dependências; ambiente e serviços continuam em `infra/`. `utils/` e `logs/`
não são necessários nesta implementação. Estado e memória são locais ao processo;
nenhum banco ou histórico de conversas foi adicionado.

## Instalar e usar

Pela raiz, em um ambiente virtual Python 3.11+ ativo:

```powershell
python -m pip install -e "packages/agents/agent-planejador[dev]"
python -m ratatouille_agents.agents.planejador --listar-ferramentas
python -m ratatouille_agents.agents.planejador entrada.json --despensa caminho/despensa.csv
```

`entrada.json` segue [`entrada_planejador.schema.json`](data/entrada_planejador.schema.json).
O **catálogo `despensa.csv` está ausente**, desde antes da migração. Forneça uma
despensa compatível por `--despensa`/`despensa=DataFrame`, ou recoloque o catálogo
em `data/despensa.csv`.
Os artefatos SOM não substituem a despensa POF. Não há catálogo fictício de produção.

```python
from ratatouille_agents.agents.planejador import Planejador, ExecutorPlanejador

# Uma instância por pessoa/sessão. despensa é um DataFrame fornecido pelo consumidor.
agente = Planejador.da_entrada(entrada, despensa=despensa)
executor = ExecutorPlanejador(agente)
opcoes = executor.executar("opcoes", {"refeicao": "almoco"})
executor.executar("escolher", {"refeicao": "almoco", "posicao": 0})
estado = executor.executar("estado")
# O consumidor pode guardar estado e repassá-lo como estado_bandit=estado.
```

Perfis a partir de 18 anos são aceitos; aos 18, a resposta avisa que usa equações
de adultos. Gestantes, lactantes e menores de 18 continuam fora do escopo.
`dados_dri` aceita `atividade` ou `pal` contínuo (1,40–2,40, passo 0,01).
Com PAL, Anjos é o padrão e usa seu valor exato; sem PAL, o padrão é EER 2023.
EER explícito com PAL informa o enquadramento em categoria.

As ferramentas são `metas`, `dia`, `opcoes`, `escolher`, `substitutos`, `trocar`,
`estado` e `novo_dia`. `executor.ferramentas()` fornece os contratos independentes
de provedor. Escolha e troca exigem opções já exibidas na mesma sessão;
`novo_dia` limpa essas opções e preserva o aprendizado. `estado` contém somente
LinUCB, sem perfil, catálogo, opções exibidas ou gerador aleatório.
Os métodos Python originais continuam disponíveis, inclusive `explicar`.

Nenhuma restrição pode ser desativada pelos argumentos das ferramentas. Quando
não há candidatos permitidos, `opcoes` retorna `sem_opcoes_seguras=true`, motivo
e lista vazia. O [adaptador LLM](../../montador-agent/README.md) seleciona chamadas
estruturadas pela [FastAPI temporária](../../../apps/ai-api/README.md); filtros e
revalidação de trocas continuam obrigatórios no executor. A substituição desse
transporte por Django está prevista. Integração com web/worker e validação clínica
permanecem futuras.

## Validar

```powershell
python -m pytest packages/agents/agent-planejador/tests -m "not catalogo"
python -m pytest packages/agents/agent-planejador/tests -m catalogo  # exige despensa.csv completo
python -m pytest packages/agents/agent-planejador/tests             # suíte completa, sem ocultar a ausência
```

Os testes novos usam uma despensa reduzida construída com registros reais da TBCA.
O marcador `catalogo` seleciona os 30 casos que dependem do arquivo ausente,
incluindo o novo exemplo de entrada do Guardião;
não há skip automático. Para treinar novamente o SOM, instale
`packages/agents/agent-planejador[som]` e execute `python packages/agents/agent-planejador/scripts/treinar_som.py`.

## Exemplos anteriores

Para usar a Nutripédia, instale separadamente `packages/agents/example[rag,dev]`.
Ela usa o namespace `ratatouille_agents_example` e o comando `nutripedia-example`.
Sem o extra `rag`, seus testes unitários não exigem Gemini nem PyTorch:

```powershell
python -m pip install -e "packages/agents/example[dev]"
python -m pytest packages/agents/example/tests
```

As configurações e chaves continuam em `infra/.env`; nenhum segundo `.env` é criado.
