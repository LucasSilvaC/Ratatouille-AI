# Agente Planejador

O agente principal é o **Planejador**, migrado de `packages/recommendation`.
Executa ferramentas nutricionais e ML clássico local (LinUCB e SOM), com uma
camada LLM opcional também em Python. Motor e conversa ficam neste pacote;
a API HTTP fica em `apps/api`, no Django REST Framework.
A Nutripédia e todo o conteúdo anterior estão isolados em
[`../example/`](../example/README.md), como outro pacote Python.

## Estrutura

```text
packages/agents/agent-planejador/
  pyproject.toml
  agent.py       # coordena metas, montagem, avaliação e trocas
  executor.py    # executa somente ferramentas registradas, com JSON Schema
  cliente.py     # sessão pública com pedidos JSON e envelope de resultado v1
  conversa.py    # histórico e loop de ferramentas da LLM sobre o executor local
  cli_conversa.py # conversa de terminal em Python
  serializacao.py # JSON compartilhado por conversa, CLI e API
  state.py       # combinações em cache e opções exibidas por sessão
  memory.py      # exportação/restauração das preferências LinUCB
  tools/         # regras nutricionais, geração de cardápio, personalização ML
  models/        # protocolo do modelo e adaptador OpenAI
  prompts/       # instruções da conversa, incluídas no pacote instalado
  dialogo/       # resultado estruturado, confirmações e histórico limitado
  cliente.py     # fachada JSON com perfil validado e envelope de resultado v1
  sessao.py      # snapshots JSON versionados para restauração entre pedidos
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
não são necessários nesta implementação. O pacote não depende de banco. A API
Django persiste snapshots cifrados por sessão; a CLI mantém sua sessão em memória.
O histórico da conversa não contém o perfil completo nem as matrizes LinUCB.

## Instalar e usar

Pela raiz, em um ambiente virtual Python 3.11+ ativo:

```powershell
python -m pip install -e "packages/agents/agent-planejador[dev,llm]"
python -m ratatouille_agents.agents.planejador --listar-ferramentas
python -m ratatouille_agents.agents.planejador entrada.json --despensa caminho/despensa.csv
```

`entrada.json` segue [`entrada_planejador.schema.json`](data/entrada_planejador.schema.json).
O **catálogo `despensa.csv` está ausente**, desde antes da migração. Forneça uma
despensa compatível por `--despensa`/`despensa=DataFrame`, ou recoloque o catálogo
em `data/despensa.csv`.
Os artefatos SOM não substituem a despensa POF. Não há catálogo fictício de produção.

## Contrato para consumidores Python e JSON

A entrada do perfil segue [entrada_planejador.schema.json](data/entrada_planejador.schema.json).
`ClientePlanejador` valida esse perfil na criação e mantém uma sessão para uma única
pessoa. Use sequencialmente a mesma instância para gerar opções, escolher e trocar.
Uma nova execução da CLI cria outra sessão; ela não recupera opções da execução anterior.
Essa fachada recebe ordens estruturadas de um consumidor confiável: `escolher`,
`trocar` e `novo_dia` executam imediatamente. Na conversa LLM, essas operações
apenas geram propostas que exigem confirmação explícita pela aplicação.

```python
from ratatouille_agents.agents.planejador import ClientePlanejador

cliente = ClientePlanejador(entrada, despensa=despensa)  # dict e DataFrame
resultado = cliente.executar({
    "ferramenta": "opcoes",
    "argumentos": {"refeicao": "almoco"},
})
if resultado["ok"]:
    opcoes = resultado["dados"]["opcoes"]
# Exiba sempre resultado["avisos"] e resultado["avisos_metas"].
```

O pedido exige `ferramenta` e `argumentos`, inclusive `{}` para operações sem
argumentos. [execucao_planejador.schema.json](data/execucao_planejador.schema.json)
define cada operação com seus argumentos, enums, limites e rejeição de campos extras.
[resultado_execucao.schema.json](data/resultado_execucao.schema.json) valida o
**envelope**, não todos os campos internos específicos de `dados` nem segurança clínica.

```json
{
  "versao": "1",
  "ok": true,
  "ferramenta": "escolher",
  "dados": { "registrado": true, "refeicao": "almoco", "posicao": 0 },
  "avisos": [],
  "avisos_metas": [],
  "erro": null
}
```

| Operação      | Conteúdo de `dados` em sucesso                              |
| ------------- | ----------------------------------------------------------- |
| `metas`       | Metas do dia e por refeição, método e avisos da calculadora |
| `opcoes`      | Refeição, metas, avaliação, `sem_opcoes_seguras` e `opcoes` |
| `dia`         | Data, energia diária e opções por refeição                  |
| `escolher`    | `registrado`, `refeicao` e `posicao`                        |
| `substitutos` | Item original, substitutos e quantidade barrada pela trava  |
| `trocar`      | Opção atualizada, com itens e totais recalculados           |
| `explicar`    | Refeição, preferências e aversões aprendidas                |
| `estado`      | Matrizes LinUCB por refeição; não é uma sessão completa     |
| `novo_dia`    | `data` efetiva em ISO 8601                                  |

Em erro de operação, `ok=false`, `dados=null` e `erro` contém `codigo` e `mensagem`.
Os códigos são `pedido_invalido`, `operacao_recusada` e `catalogo_indisponivel`.
Os avisos continuam presentes. Falhas ao **criar** a sessão são exceções:
`jsonschema.ValidationError` para perfil fora do schema, `ValueError` para regras
de domínio/configuração e `OSError` para catálogo ausente/inacessível. Falhas de
programação não são convertidas silenciosamente em erro de negócio.

Para instalar pelo lockfile e inspecionar todos os contratos, pela raiz:

```powershell
python -m uv sync --project packages/agents/agent-planejador --locked --python 3.11
python -m uv run --project packages/agents/agent-planejador --locked python -m ratatouille_agents.agents.planejador --contrato
```

Salve um pedido, por exemplo `{"ferramenta":"opcoes","argumentos":{"refeicao":"almoco"}}`,
em `pedido.json` e execute com perfil e catálogo próprios:

```powershell
python -m uv run --project packages/agents/agent-planejador --locked python -m ratatouille_agents.agents.planejador entrada.json --despensa caminho/despensa.csv --pedido pedido.json
```

Esse modo escreve o envelope em stdout e retorna código 0 para sucesso ou 2 para
erro. Erros de leitura/configuração anteriores à criação da sessão vão para stderr.
`--contrato` não exige catálogo, chave ou servidor. Os modos anteriores
`--ferramenta`/`--argumentos` e `--listar-ferramentas` continuam disponíveis, com
sua saída original. Consumidores novos devem preferir o envelope v1.
O [perfil de exemplo](data/entrada.exemplo.json) pode ser copiado para iniciar
um teste local; ele não contém dados pessoais nem substitui validação do perfil real.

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

Para continuar uma sessão completa entre processos, use `sessao.exportar_planejador`
e `sessao.restaurar_planejador`, mantendo o perfil, o catálogo e a chave da pessoa
vinculados à sessão. O snapshot JSON preserva as opções exibidas, as preferências,
a data e o gerador aleatório. Caches de combinações são reconstruídos quando
necessário. `ClientePlanejador.do_executor(executor)` reutiliza o motor restaurado
com o envelope v1. A conversa exporta e restaura seu estado separadamente, sem
serializar o modelo nem suas credenciais. A API Django fornece essa persistência.

Perfis a partir de 18 anos são aceitos; aos 18, a resposta avisa que usa equações
de adultos. Gestantes, lactantes e menores de 18 continuam fora do escopo.
`dados_dri` aceita `atividade` ou `pal` contínuo (1,40–2,40, passo 0,01).
Com PAL, Anjos é o padrão e usa seu valor exato; sem PAL, o padrão é EER 2023.
EER explícito com PAL informa o enquadramento em categoria.

As ferramentas são `metas`, `dia`, `opcoes`, `escolher`, `substitutos`, `trocar`,
`estado`, `explicar` e `novo_dia`. `executor.ferramentas()` fornece os contratos independentes
de provedor. Escolha e troca exigem opções já exibidas na mesma sessão;
`novo_dia` limpa essas opções e preserva o aprendizado. `estado` contém somente
LinUCB, sem perfil, catálogo, opções exibidas ou gerador aleatório.
Os métodos Python originais continuam disponíveis, inclusive `explicar`.

Nenhuma restrição pode ser desativada pelos argumentos das ferramentas. Quando
não há candidatos permitidos, `opcoes` retorna `sem_opcoes_seguras=true`, motivo
e lista vazia. A conversa Python seleciona chamadas estruturadas diretamente
no executor; filtros e revalidação de trocas continuam obrigatórios. A
[API Django](../../../apps/api/README.md#planejador-http) expõe ferramentas, conversa
e confirmações por HTTP autenticado. O Django importa este pacote diretamente e
fornece a despensa PostgreSQL. Integração com web/worker e validação clínica
permanecem futuras.

## Conversa com LLM

`ConversaPlanejador` recebe um `ExecutorPlanejador` e um modelo que implementa
`models.base.Modelo`. `models.openai_model.ModeloOpenAI` usa o SDK Python OpenAI,
com `gpt-4o-mini`, timeout de 30 segundos e até duas tentativas adicionais de rede.
O provedor é opcional (`[llm]`); o motor determinístico não depende dele.

```python
from ratatouille_agents.agents.planejador.conversa import ConversaPlanejador
from ratatouille_agents.agents.planejador.models.openai_model import ModeloOpenAI

modelo = ModeloOpenAI()  # OPENAI_API_KEY apenas no ambiente do servidor
try:
    conversa = ConversaPlanejador(executor, modelo, max_passos=8)
    resposta = conversa.responder("Mostre as opções do almoço")
    print(resposta.texto)
finally:
    modelo.close()
```

O histórico é mantido entre chamadas de `responder`. Avisos acompanham o contexto
desde a primeira chamada e as respostas das ferramentas. `estado` não é exposto
à LLM. Argumentos inválidos retornam como erro ao modelo, sem alterar o perfil;
ao atingir o limite, a conversa devolve `limite_atingido=True`. Uma instância é
de uma única pessoa e deve ser usada sequencialmente. A saída textual do modelo
continua sendo gerada por LLM; os testes não constituem validação clínica.

O resultado da conversa também expõe `avisos`, `avisos_metas` e `dados`, uma
sequência de retornos de ferramentas com `ferramenta` e `resultado`. A aplicação
deve apresentar esses campos canônicos ao usuário, independentemente da explicação
livre em `texto`; esse texto não é validado semanticamente.
`acoes_pendentes` contém propostas de `escolher`, `trocar` e `novo_dia`.
Após mostrar a proposta e obter a decisão do usuário, o consumidor chama
`conversa.confirmar(acao.id)`. Esse identificador é de uso único e a confirmação
verifica se a opção continua atual. O modelo não possui ferramenta de confirmação.
Uma nova chamada a `responder` cancela a proposta anterior. No terminal, use
`confirmar <id>` após conferir a ação mostrada. Ações diretas do executor ou da
fachada continuam sob responsabilidade do consumidor confiável.

O histórico mantém até 10 turnos e 120.000 caracteres JSON, configuráveis por
`max_turnos` e `max_caracteres`. Remove turnos completos e preserva as instruções
iniciais. Se um único turno exceder o limite, retorna `limite_atingido=True` e
descarta esse turno; falhas do provedor também descartam o turno incompleto.
Consultas já realizadas podem ter atualizado as opções em memória; esse descarte
não é rollback do motor. Os limites são de caracteres, não uma estimativa de tokens.

Para conversar no terminal, configure `OPENAI_API_KEY`, `MONTADOR_ENTRADA` e
`AI_API_DESPENSA` em `infra/.env` e execute `pnpm montador:conversa` pela raiz.
Não é preciso subir um servidor HTTP para a CLI. Veja o [guia central de infraestrutura](../../../infra/README.md#planejador-django-e-conversa-local).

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
