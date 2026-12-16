# API Django do RatatouilleAI

Esta API fornece autenticação, catálogo alimentar, perguntas, respostas e planejamento pelo
Django REST Framework (DRF). O ORM do Django administra o esquema no PostgreSQL
e integra os modelos aos serializers, à autenticação e ao Django Admin.

## Começar

Para executar a API inteira no Docker, use `pnpm infra:up api`. Para executar o
Django na máquina com o PostgreSQL do Compose, use Python 3.14 e execute pela raiz:

```powershell
python -m venv apps/api/env
apps/api/env/Scripts/python.exe -m pip install -r apps/api/requirements.txt
apps/api/env/Scripts/python.exe -m pip install -e "packages/agents/agent-planejador[llm]"
apps/api/env/Scripts/python.exe -m pip install -e "packages/agents/agent-guardiao[llm]"
```

Para gravar respostas, configure o ARN e a chave pública em
`DJANGO_RESPONSE_KMS_KEY_ID` e `DJANGO_RESPONSE_PUBLIC_KEY`. Veja o
[guia de criptografia](../../infra/database/README.md#criptografia-das-respostas)
para migrar dados de uma instalação existente.

```powershell
pnpm infra:db api-db-init
node infra/scripts/with-env.mjs docker compose --project-directory infra --file infra/compose.yaml wait api-db-init
node infra/scripts/with-env.mjs apps/api/env/Scripts/python.exe apps/api/manage.py migrate
node infra/scripts/with-env.mjs apps/api/env/Scripts/python.exe apps/api/manage.py seed_catalog
node infra/scripts/with-env.mjs apps/api/env/Scripts/python.exe apps/api/manage.py runserver
```

`api-db-init` provisiona a base e a credencial da API no PostgreSQL local.
`migrate` cria as tabelas e aplica as migrações pendentes nessa base.
`seed_catalog` carrega o catálogo inicial quando as quatro tabelas do catálogo estão
vazias. Se alguma já tiver registros, o comando preserva o catálogo existente.
Em ambos os casos, provisiona as 18 perguntas do cadastro alimentar. O seed de
perguntas é idempotente por código e preserva customizações e respostas.
Veja a [referência do banco e do seed](../../infra/database/README.md).

### Despensa do planejador

Em uma base nova, `seed_catalog` já carrega a despensa. Em uma base existente
que ainda não tem a despensa, importe-a após migrar:

```powershell
$pythonApi = (Resolve-Path apps/api/env/Scripts/python.exe).Path
node infra/scripts/with-env.mjs $pythonApi apps/api/manage.py importar_despensa caminho/despensa.csv
```

A carga reaproveita os códigos de `alimento` e preserva registros existentes.
Ela mantém `id_base` no formato atual. O valor `0` em `alergeno_leite` registra
que o classificador do catálogo não detectou leite.

A despensa do PostgreSQL oferece ao planejador somente entradas com as oito
marcações de alérgenos preenchidas com `0` ou `1`. As restrições do perfil
são avaliadas depois. Uma preparação já catalogada na despensa com marcações
completas continua elegível nessa primeira etapa.

No processo Django que executar o planejador, carregue
`apps.foods.despensa.carregar_despensa()` em um `DataFrame` e reutilize o
resultado entre pedidos. Passe o catálogo em
`Planejador.da_entrada(entrada, despensa=catalogo)`. Recarregue o catálogo
quando os dados mudarem.

Para gerar o JSON de almoço usando o PostgreSQL, execute pela raiz:

```powershell
$pythonApi = (Resolve-Path apps/api/env/Scripts/python.exe).Path
node infra/scripts/with-env.mjs $pythonApi apps/api/manage.py gerar_planejamento --refeicao almoco
```

Use `--refeicao dia` para gerar o dia inteiro e `--entrada perfil.json` para
carregar um perfil próprio. Sem esse arquivo o comando usa o perfil de teste.

O comando importa o pacote canônico `ratatouille_agents.agents.planejador`.
O CSV completo está em `packages/agents/agent-planejador/data/despensa.csv`;
a API HTTP usa a despensa já carregada no PostgreSQL. Ferro e B12 disponíveis
no catálogo são transmitidos ao motor; medições ausentes desses dois nutrientes
entram como zero, sem invalidar registros anteriores. Os demais nutrientes
obrigatórios continuam exigidos.

O perfil explícito de sessão aceita `refeicoes_por_dia` (3 ou 5; padrão 5), ou
`refeicoes` com as três principais ou as cinco refeições completas. No cadastro,
`cafe`, `lanche_manha` e `lanche_tarde` são traduzidos para os nomes do pacote;
combinações diferentes são recusadas para planejamento. Novos lanches são
`lanche_da_manha` e `lanche_da_tarde`; `lanche` fica para sessões legadas de quatro
refeições. Metadados de sessão e avisos usam a mesma calculadora do motor.

## Planejador HTTP

O Django importa o motor Python diretamente; não há FastAPI nem transporte HTTP
interno. Instale o pacote no mesmo ambiente da API e aplique as migrações.
Todas as rotas abaixo exigem JWT e limitam os recursos ao titular autenticado,
inclusive quando o solicitante é staff.

| Método e caminho sob `/api/planejador/sessoes/` | Entrada                                                       | Resultado                                        |
| ----------------------------------------------- | ------------------------------------------------------------- | ------------------------------------------------ |
| `POST /`                                        | `entrada` validada pelo schema do Planejador; `data` opcional | Sessão e `versao` inicial                        |
| `GET /{id}/`                                    | —                                                             | Metadados e versão atual                         |
| `DELETE /{id}/`                                 | `versao`                                                      | Exclui a sessão                                  |
| `POST /{id}/executar/`                          | `versao`, `ferramenta`, `argumentos`                          | Envelope v1 do executor                          |
| `POST /{id}/mensagens/`                         | `versao`, `mensagem`                                          | Texto, dados canônicos, avisos e ações pendentes |
| `POST /{id}/confirmacoes/`                      | `versao`, `acao_id`                                           | Executa uma ação pendente de uso único           |

Por exemplo, crie uma sessão com `{"entrada": {...}}` e use o identificador e a
versão retornados em um pedido `{"versao": 1, "ferramenta": "opcoes",
"argumentos": {"refeicao": "almoco"}}`. Use a nova versão em cada pedido seguinte.
Mudança concorrente ou versão antiga retorna `409`; sessão ausente, expirada ou
de outro titular retorna `404`. Entradas inválidas retornam `400`; catálogo ou
provedor indisponível retorna `503`, pelo handler central da API.

As ferramentas são `metas`, `dia`, `opcoes`, `escolher`, `substitutos`, `trocar`,
`explicar`, `estado` e `novo_dia`. As operações diretas executam imediatamente a
instrução explícita do consumidor autenticado. Na conversa, `escolher`, `trocar`
e `novo_dia` apenas propõem ações; o consumidor deve exibi-las e pedir confirmação
antes de chamar `/confirmacoes/`. O modelo não confirma ações.
Exiba sempre os dados e avisos canônicos, independentemente do texto da LLM.
Operações diretas que mudam as opções ou preferências reiniciam o contexto da
conversa e cancelam propostas anteriores. Consultas de metas, estado, explicação
e substitutos preservam a proposta pendente.
As ferramentas `evitar_alimento` e `preferir_menos` recebem `termo` e persistem
pedidos na sessão cifrada. Na conversa, também exigem confirmação externa.
`preferencias` e `metas_macro` consultam o estado canônico. Alterações de
preferência cancelam opções e confirmações anteriores; elas preservam os vetos
obrigatórios do perfil.
Na sessão ativa do perfil, esses pedidos também atualizam as preferências
persistidas usadas na geração dos próximos dias e invalidam os dias anteriores.
Sessões explícitas independentes mantêm preferências no próprio snapshot.

Sessões expiram após 24 horas, com até três sessões ativas por titular. Snapshots
JSON versionados preservam o catálogo usado na criação, o perfil, as opções,
preferências, histórico e confirmações entre requisições e processos. O conteúdo
fica cifrado no banco com uma chave derivada de `DJANGO_SECRET_KEY`; mantenha-a
estável e protegida. Alterar a chave impede recuperar sessões anteriores.
Os retornos recebem `Cache-Control: private, no-store`. Não registre perfil,
conversa ou respostas de ferramentas nos logs.

O snapshot de catálogo permanece fixo durante a sessão; crie outra sessão para
usar dados atualizados. O tamanho cifrado máximo é 32 MiB. Para remover sessões
expiradas, execute `limpar_sessoes_planejador`; agende esse comando no ambiente
conforme a retenção definida:

```powershell
node infra/scripts/with-env.mjs apps/api/env/Scripts/python.exe apps/api/manage.py limpar_sessoes_planejador
```

A conversa HTTP exige `PLANEJADOR_LLM_HABILITADO=true` e `OPENAI_API_KEY` em
`infra/.env`; por padrão fica desativada. As rotas determinísticas têm limite de
30 pedidos por minuto por usuário; mensagens e confirmações compartilham o limite
de 10 pedidos por minuto. Exceder o limite retorna `429` e `Retry-After`.
Há no máximo quatro passos do modelo por mensagem. O SDK e a chave ficam no servidor, com chamadas sequenciais.
O processo não mantém transação de banco durante a espera pelo provedor. Ao
salvar, compara a versão de forma atômica: apenas uma alteração concorrente é
aceita. Duas mensagens simultâneas podem consumir chamadas ao provedor antes
de uma delas receber `409`; o consumidor deve serializar pedidos por sessão.
Confirmar uma ação já proposta não requer nova chamada à OpenAI nem a flag LLM.

A entrada é um perfil explícito, validado para essa sessão. O cadastro alimentar
cifrado não é decifrado nem sincronizado automaticamente. Integração com o web-app,
worker e validação clínica continuam futuras. Quando há um perfil persistido do
titular, seu bloqueio prevalece e seus vetos, exclusões e faixas obrigatórias são
combinados com a entrada explícita. Uma entrada enviada pelo cliente não representa
aprovação clínica. Sem perfil persistido, a rota explícita mantém o contrato
determinístico anterior.

### Cadastro, Guardião e planos diários

`PUT /api/planejador/perfil/` recebe o cadastro tipado existente, `nao_misturar`,
`metodo` e `versao` opcional. A aplicação adapta os IDs e unidades do cadastro ao
pacote `ratatouille_agents.agents.guardiao`, calcula a avaliação no servidor e
produz a entrada canônica do Planejador. Não recebe `ResultadoGuardiao`, aprovação
ou `revisado_por` do cliente. O questionário cifrado permanece separado.

A matriz versionada no pacote Guardião é a autoridade para condições de saúde;
somente linhas aprovadas no servidor podem habilitar atendimento. Sugestões,
citações e IDs válidos da LLM continuam pendentes de avaliação. Vetos e evidência
inconclusiva impedem o planejamento. `avaliacao.status_guardiao` conserva o estado
do Guardião; `PENDENTE` e `NAO_PERMITIDO` correspondem a `BLOQUEIA` e deixam
`entrada`/`metas` nulas. `COM_CUIDADOS` corresponde a `PARCIAL`.
As fontes e sugestões ficam em `avaliacao.guardiao`, separadas das regras
executáveis. As listas `itens`, `avisos`, `motivos` e `pendencias` continuam
disponíveis para apresentação.

As rotas `GET /api/planejador/perfil/`, `POST /api/planejador/dias/gerar/`,
`GET /api/planejador/dias/?inicio=AAAA-MM-DD&fim=AAAA-MM-DD` e as operações do
dia em `/api/planejador/dias/{data}/` reutilizam titularidade, cifragem e controle
de versão. A geração aceita de um a 14 dias. Alterações de restrições, exclusões
ou faixas invalidam todas as sessões anteriores do titular e marcam os dias com
`precisa_revalidacao`. Escolhas, trocas e consulta de substitutos de um dia antigo
retornam `409` até a regeneração. A primeira gravação de perfil também invalida
sessões explícitas anteriores. Alterações concorrentes de perfil impedem gravar
sessões ou planos calculados com a versão anterior.
O perfil registra o hash da matriz e das fichas do servidor. Alterá-las impede
reutilizar a análise antiga: operações retornam `409` até reenviar o cadastro
por `PUT /api/planejador/perfil/` e regenerar os dias. Perfis legados sem hash
também precisam dessa reavaliação. O cliente não escolhe esse hash.

A Nutripédia é opcional: configure `GUARDIAO_RAG_HABILITADO=true` e a chave Gemini
somente em `infra/.env`, com as dependências opcionais RAG do pacote Guardião.
`GUARDIAO_EXTRACAO_HABILITADA=true` ativa a extração estruturada com OpenAI quando
o RAG está ativo. O provedor recebe apenas a categoria, declaração e fontes
necessárias; nome, nascimento, peso e o cadastro completo não são enviados.
Por padrão ambos os recursos estão desativados. Falha na inicialização do RAG
habilitado retorna `503`; falhas de consulta ou extração mantêm avisos e não
liberam declarações sem política aprovada. Uma declaração que exige análise
permanece pendente até revisão. Essas chamadas ocorrem fora de transações de banco.

- [Swagger](http://127.0.0.1:8000/api/swagger/) para ver e testar os endpoints.
- [Esquema OpenAPI](http://127.0.0.1:8000/api/schema/) para consultar o contrato em formato estruturado.
- [Django Admin](http://127.0.0.1:8000/admin/) no modo local. Crie uma conta local com `node infra/scripts/with-env.mjs apps/api/env/Scripts/python.exe apps/api/manage.py createsuperuser`.

No Swagger, envie `username` e `password` para `POST /api/token/`. Cole o valor de `access` em **Authorize**. O Swagger adiciona o prefixo `Bearer`; em um cliente HTTP próprio, envie `Authorization: Bearer <access>`. Use `POST /api/token/refresh/` com o valor de `refresh` para renovar o acesso.

Novos tokens de acesso duram 15 minutos e o token de renovação dura um dia.
Login, cadastro e renovação retornam HTTP `429` com `Retry-After` quando o
limite por IP é atingido. Veja o [guia de HTTPS e limites](../../infra/README.md#publicar-por-https).

## Onde a requisição passa

1. [project/urls.py](project/urls.py) encaminha os caminhos que começam com `/api/` para [apps/urls.py](apps/urls.py). Esse segundo arquivo liga cada caminho à sua view e define seu nome para uso com `reverse()`.
2. A **view** executa a operação HTTP. Por exemplo, `ListCreateAPIView` implementa `GET` para listar e `POST` para criar. A view declara quais permissões se aplicam e qual conjunto de registros pode ser consultado.
3. O DRF lê o JSON recebido e entrega dados Python ao **serializer**, que os valida antes de salvar. Na saída, o serializer converte os registros em valores simples que o DRF pode renderizar como JSON.
4. O **modelo** representa a tabela no ORM. Métodos como `Alimento.objects.filter(...)` montam uma consulta, e o Django gera o SQL ao avaliar o resultado. Restrições e relações também podem ser impostas diretamente pelo banco.

Views de listagem aplicam filtros ao conjunto autorizado e só então paginam os resultados. As listas paginadas devolvem `count`, `next`, `previous` e `results`.

## Onde fazer alterações

| Caminho                                                                                                 | Responsabilidade                                                                                                                                   |
| ------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| [accounts/](apps/accounts/)                                                                             | Cadastro, perfil, exclusão de conta e senhas. A equipe pode consultar apenas o ID e o nome de usuário de outras contas.                            |
| [foods/](apps/foods/)                                                                                   | Classes, alimentos, nutrientes e medições. `filters.py` descreve filtros de listagem que também aparecem no Swagger.                               |
| [diagnosis/](apps/diagnosis/)                                                                           | Perguntas com opções ou texto livre explícito. Somente o autor acessa suas respostas.                                                              |
| [models.py](apps/models.py)                                                                             | Modelos compartilhados. `User` amplia o usuário do Django e usa a tabela `auth_user`.                                                              |
| [permissions.py](apps/permissions.py), [pagination.py](apps/pagination.py), [mixins.py](apps/mixins.py) | Regras reutilizadas. Catálogo e perguntas permitem leitura autenticada e escrita por staff. Uma exclusão bloqueada por vínculo retorna HTTP `409`. |
| [templates/api/](apps/templates/api/)                                                                   | Assunto e corpo do e-mail de recuperação e páginas de confirmação servidas pelo Django. A entrega real usa SMTP.                                   |
| [migrations/](apps/migrations/README.md) e [tests/](apps/tests/README.md)                               | Histórico do banco e testes automatizados.                                                                                                         |

Por exemplo, `GET /api/alimentos/?descricao=banana&classe=8` combina a busca por trecho de descrição e o ID da classe. Use `search` para buscar pelo código, pela descrição ou pelo nome da classe no mesmo parâmetro.

A configuração de ambiente e SMTP fica em [infra/README.md](../../infra/README.md). Use uma `DJANGO_SECRET_KEY` estável no ambiente do processo para manter JWTs, sessões e links de recuperação válidos entre reinícios.

O titular pode excluir a conta com `DELETE /api/usuarios/<id>/`. A operação
remove o perfil, as respostas associadas e os registros dos tokens de renovação.
No Admin local, só superusuários administram contas, e o formulário não exibe
campos do perfil alimentar. Veja a
[regras de coleta e acesso](../../infra/database/README.md#coleta-e-acesso).

O Django cifra as respostas antes de gravar e retorna apenas metadados
ao titular autenticado, inclusive após envio ou edição. O titular pode
substituir ou excluir uma resposta e filtrar a listagem por `pergunta`.
As rotas de perfil, listagem de contas e respostas do questionário retornam
`Cache-Control: private, no-store` em operações bem-sucedidas para evitar a
reutilização por caches.

## Erros e auditoria

As rotas DRF exigem autenticação por padrão. As exceções são declaradas nas
rotas públicas de conta e na documentação, disponível apenas em ambiente local.
O health check continua público.

### Provisionamento de contas do piloto

Confirme a posse do e-mail antes de provisionar cada conta. Com as migrações
aplicadas, execute a partir da raiz:

```sh
docker compose --env-file infra/.env -f infra/compose.yaml exec api python manage.py provision_pilot_account
```

Informe o nome de usuário e o e-mail confirmado. Oriente a pessoa a definir
a senha pelo fluxo de recuperação. Use `--staff` apenas para operadores
autorizados a alterar catálogo e perguntas. Contas anteriores à migração
precisam de revisão antes de ingressar no piloto.

Erros em `/api/` retornam JSON com `code`, `message` e `request_id`. Erros de
validação incluem `fields`, com os códigos por campo, como
`{"email": ["invalid"]}`. Os status HTTP e cabeçalhos como `WWW-Authenticate`
e `Retry-After` continuam disponíveis. O cabeçalho `X-Request-ID` identifica
também respostas bem-sucedidas.

O logger `api.audit` registra operações de conta e respostas, escritas no
catálogo e no questionário e falhas internas da API. A trilha usa evento,
hora UTC, status, ID de requisição e, quando identificado na requisição, ID interno
do ator. Restrinja o acesso aos logs e defina a retenção no ambiente do piloto.
Confira a [matriz de testes](apps/tests/README.md#cenários-de-segurança-do-piloto).

## Cadastro alimentar tipado

Após a migração `0007`, execute `seed_catalog` ou somente `seed_questionnaire`.
`GET /api/perguntas/` publica perguntas ordenadas por `ordem` e ID, com código,
tipo, grupo, obrigatoriedade, unidade, limites e `valor_padrao`. Opções tipadas
usam `valor` e `rotulo`; opções legadas continuam sendo strings. Os tipos são
`texto`, `numero`, `data`, `booleano`, `escolha_unica` e `escolha_multipla`.

`POST /api/cadastro/` exige JWT e JSON. Consulte os [18 campos e limites](../../specs/009/spec.md)
e o [exemplo JSON completo](../../specs/009/plan.md). Os IDs das opções seguem os
protótipos e estão nas perguntas de código `cadastro.<campo>.v1`.

Campos desconhecidos, `null`, tipos incorretos, valores fora dos enums,
duplicatas e combinações inválidas retornam `400`, sem gravação parcial.
Números e booleanos não são aceitos como strings. Os padrões publicados de
região, PAL e refeições orientam a interface; não substituem campos obrigatórios
omitidos. Checkboxes omitidos viram `false`, grupos opcionais omitidos viram
`[]`, e textos/pronome opcionais omitidos permanecem não respondidos.
O pronome aceita `""` como preferência por não informar. Catálogo incompleto
retorna `503`.

O sucesso retorna `201` com `{"respostas": [...]}`. Cada item contém somente
`id`, `pergunta`, `usuario` e `criada_em`. Cada POST acrescenta um conjunto
histórico. O perfil legado não é sincronizado e o retorno recebe
`Cache-Control: private, no-store`. O log registra somente evento e metadados
permitidos, sem conteúdo do cadastro.

`POST /api/respostas/` continua aceitando `pergunta` e `resposta`, agora com o
valor JSON correspondente ao tipo da pergunta. `PATCH /api/respostas/<id>/`
substitui somente a resposta identificada e pertencente ao titular. Rascunhos
validam cada campo; a combinação entre campos é validada no envio completo.
Lista vazia, `false` e ausência de resposta são estados diferentes.

O conteúdo tipado é serializado em JSON antes da cifragem existente.
O discriminador `formato` distingue `json-v1` de `texto-v1`; o leitor interno
mantém texto legado sem reinterpretá-lo. A API recebe somente chave pública,
continua sem credencial de decifragem e não devolve o conteúdo. Contrato,
opções, unidade e limites de uma pergunta respondida exigem novo código/versão
para alterações. O texto apresentado pode ser corrigido.

No contexto de questionário, `diagnosis/domain.py` contém objetos de valor,
`registration.py` contém o agregado de cadastro e a porta de repositório,
`application.py` coordena o caso de uso e `repositories.py` implementa a
transação Django. Os serializers adaptam HTTP. Não há integração clínica,
LLM ou sincronização com o planejador nesta coleta.

### Política de validação

- Defina os campos de entrada e saída nos serializers. No questionário, mantenha
  invariantes e combinações no domínio puro; serializers adaptam erros ao
  contrato HTTP. Valide filtros pelo contrato da rota.
- Derive titularidade e privilégios da autenticação. Declare campos de saída
  explicitamente, mantenha segredos como somente escrita e preserve as
  restrições do banco como última linha de validação da integridade.
- Use o handler central para exceções do DRF. Retorne códigos estáveis por
  campo e mensagens gerais, sem valores recebidos. Preserve status e
  cabeçalhos de autenticação, métodos permitidos e espera para nova tentativa.
  Falhas inesperadas retornam um erro genérico.

### Política de logs do piloto

- A trilha permite apenas evento predefinido, horário UTC, nível, status,
  ID de requisição e ID interno do ator autenticado quando identificado.
  O ID do ator é um dado pessoal indireto. Restrinja o acesso à trilha e
  defina a retenção no coletor.
- Falhas aceitam códigos fixos para banco, configuração, SMTP e causa
  inesperada. Quando não houver um evento específico para um erro interno,
  a trilha pode incluir o nome estático da rota. O `202` da recuperação
  sinaliza o recebimento da solicitação. Uma falha de envio conhecida é
  registrada internamente com o mesmo ID de requisição.
- Exclua dos logs senhas, JWTs, links de recuperação, cookies, cabeçalhos,
  chaves, credenciais de serviço, e-mails, nomes, IPs, IDs de conta-alvo,
  conteúdo do perfil e do questionário, corpos HTTP, URLs e seus parâmetros,
  SQL com valores, mensagens de exceção e stack traces brutos.
- Aplique a política também ao proxy, aos logs da hospedagem e ao coletor
  conforme o [guia de infraestrutura](../../infra/README.md).
