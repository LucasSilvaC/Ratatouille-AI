# Arquitetura do RatatouilleAI

## Estado atual e destino

O monorepo contém o web-app Next.js em `apps/web` e a API Django REST em `apps/api`, que atende contas, catálogo, questionários e sessões do Planejador. `packages/agents/agent-planejador` implementa o motor determinístico, suas ferramentas nutricionais, ML clássico e conversa LLM opcional. O Django importa o pacote diretamente, fornece o catálogo PostgreSQL e persiste as sessões cifradas. `packages/agents/agent-guardiao` reúne análise do cadastro, políticas e Nutripédia opcional. Os protótipos removidos permanecem no arquivo histórico da migração. O catálogo CSV acompanha o pacote para uso local; o transporte Django usa o banco provisionado. O web-app integra perfil, dias, análise canônica e preferências estruturadas pelo gateway Django; conversa na interface e worker continuam futuros. Não há validação clínica.

```text
apps/
  web/          Next.js, interface e backend do produto
  api/          Django REST Framework, contas, catálogo, questionário e Planejador
  ai-worker/    Futuros jobs assíncronos
packages/
  agents/
    agent-planejador/  Planejador, ferramentas, estado, memória e CLI
    agent-guardiao/    Guardião, políticas, fichas e Nutripédia RAG opcional
  ai-client/    Futuro cliente TypeScript gerado
contracts/      Futuro OpenAPI exportado e contratos de eventos
infra/          Inicialização, Compose, Dockerfiles, ambiente local e bootstrap
scripts/        Futura automação de manutenção e geração, sem setup de serviços
```

## Evolução incremental

A arquitetura deve permanecer altamente extensível e evoluir por incrementos pequenos
e componíveis. Toda inicialização de serviços, configuração de ambiente, imagem,
orquestração e bootstrap deve ser definida ou coordenada em `infra/`. Novos serviços
devem se integrar ao Compose central quando estiverem implementados, preservando os
serviços existentes e evitando cópias de configuração em `apps/`. Consulte o
[guia de infraestrutura](../infra/README.md) antes de incluir um novo passo de setup.

## Comunicação e dependências

Em `apps/api/apps/diagnosis/`, o Django valida e cifra as respostas antes de
gravá-las no banco da API. Os endpoints retornam metadados. O leitor interno
desse módulo poderá ser chamado pelo worker com uma identidade própria no KMS
e o escopo de uma tarefa autorizada. O formato cifrado e as instruções de
migração estão descritos no [guia do banco](../infra/database/README.md).

```mermaid
flowchart TD
    Browser[Navegador] --> Web[Next.js]
    Web --> ProductDB[(Dados do produto)]
    Client[Cliente da API] --> Django[API Django]
    Django --> DjangoDB[(Banco da API Django)]
    Web -->|Planejamento HTTP autenticado| Django
    Django --> Agents[Planejador Python]
    Agents --> Tools[Ferramentas nutricionais e ML local]
    Django --> LLM[Conversa LLM Python]
    LLM --> Agents
    Tools -. futura porta de afinidade .-> Neural[neural]
    Django -. publica jobs .-> Queue[Futura fila]
    Queue -. consome .-> Worker[Futuro worker]
    Worker -. importa .-> Agents
    Django --> Sessions[(Sessões cifradas no banco Django)]
    Worker -.-> AIDB[(Futuros dados de IA)]
```

Linhas contínuas entre pacotes representam dependências implementadas; linhas
pontilhadas representam integrações futuras. A implementação canônica fica em
`ratatouille_agents.agents.planejador`, mapeado pelo setuptools diretamente para
`packages/agents/agent-planejador/`, sem a árvore intermediária `src/`.
Nessa raiz, `agent.py` coordena ferramentas;
`executor.py` valida chamadas por um registro fechado de JSON Schemas; `state.py`
mantém cache/opções da sessão e `memory.py` exporta/restaura preferências LinUCB.
`models/`, `prompts/` e `conversa.py` implementam a integração LLM dentro do
pacote Python. A conversa usa o `ExecutorPlanejador` diretamente, preservando o
motor independente do SDK e do framework HTTP. O transporte fica em
`apps/api/apps/planning/`, usando DRF. O perfil aceita idade
a partir de 18 e PAL contínuo, usando Anjos por padrão quando PAL é informado.
O perfil define três ou cinco refeições (padrão cinco), com lanches separados.
O cadastro Django traduz seus nomes para o contrato do pacote e recusa outras
combinações. A calculadora, a montagem e a avaliação usam as mesmas metas de
gordura, carboidrato, ferro e B12. Snapshots novos registram a programação;
snapshots anteriores continuam com quatro refeições. Catálogos anteriores podem
omitir ferro/B12, tratados como zero até atualização dos dados pelo responsável.
Uma instância pertence a uma pessoa/sessão e não oferece execução concorrente.
`sessao.py` exporta/restaura snapshots JSON versionados. O Django armazena o
conteúdo cifrado, vinculado ao titular autenticado, com versão para detectar
conflitos entre processos e expiração após 24 horas. O snapshot inclui o catálogo
da criação; mudanças de catálogo ou de restrições requerem nova sessão. Chamadas
ao modelo ocorrem fora de transações de banco. Uma atualização atômica compara a
versão ao salvar; concorrentes podem consumir provedor antes de receber `409`.
O histórico, as opções e as confirmações pertencem à
sessão; o estado LinUCB sozinho não restaura uma sessão completa.
`ClientePlanejador` oferece pedidos JSON validados e envelope de resultado v1;
o guia do pacote descreve os dados por operação. Na conversa, `dialogo/` mantém
confirmações externas à LLM, histórico limitado e resultados canônicos com avisos.
Escolhas, trocas e mudança de dia propostas pelo modelo só são executadas após
`confirmar(id)` pelo consumidor. O executor determinístico permanece disponível
para consumidores confiáveis, sem depender da conversa.
O namespace `ratatouille_agents_example` não é importado pelo agente principal.

O cadastro Django usa `guardiao_api.analisar_cadastro` e o adaptador interno
`integracao.entrada_planejador_do_guardiao` para produzir o contrato canônico do
Planejador. Aprovação e fichas são carregadas no servidor. RAG e extração são
opt-in; consultas usam categoria e declaração, sem nome, medidas ou cadastro
completo. Fontes e IDs válidos não autorizam regras de saúde novas. Somente
políticas aprovadas no servidor permitem executá-las. As fichas históricas
continuam sem revisão nutricional. Consulte a [matriz](migration-guardiao.md).

Exclusões valem na montagem, avaliação e substituição. Faixas obrigatórias são
intersectadas e verificadas após ajustar porções, sem relaxamento. Evitar alimento
é um veto; ver menos é uma penalidade limitada. Mudar preferências invalida opções
e confirmações anteriores e fica registrado no snapshot. Snapshots novos vinculam
o perfil por hash; legados sem vínculo invalidam opções ao restaurar. Alterar
restrições do perfil Django invalida sessões e impede operar dias antigos. Trava
por titular e versões protegem gravações contra alterações de perfil concorrentes.

Aplicações se
comunicam por HTTP ou fila. Pacotes Python são dependências instaláveis explícitas;
TypeScript não importa arquivos Python. API e worker conectam as implementações às
interfaces dos pacotes. Um futuro pacote neural será independente de `agents`, Django e Next.js.

A API de planejamento recebe um perfil explícito validado. Ela não possui
credencial para decifrar respostas do questionário e não sincroniza o cadastro
automaticamente. Os snapshots de planejamento usam cifragem autenticada com chave
derivada de `DJANGO_SECRET_KEY`, separada do envelope KMS do questionário.
Preservar a chave mantém as sessões recuperáveis; trocar a chave invalida a leitura.
A conversa HTTP exige opt-in e chave OpenAI somente no servidor.

No web-app, `PlanningGateway` em `application/ports` e `django-planning-gateway`
em `infrastructure/services` conectam as Server Actions à API autenticada. O serviço
consulta a sessão ativa e sua versão antes de preferências estruturadas. O frontend
exibe a análise persistida do Guardião, sem autorizar regras de saúde. JWT e renovação
permanecem no servidor Next.js; chaves dos provedores permanecem no Python. Cada
consulta Django autoriza o titular. Veja [a integração frontend](frontend-planning.md).

## Fluxos previstos

1. O Next.js salva perfil, região e preferências e envia um snapshot autenticado e
   versionado à API de IA.
2. O backend aplica políticas obrigatórias e recupera candidatos do catálogo.
3. O ranking usa preferências, diversidade e afinidade neural quando disponível.
4. O Chef Regional propõe um plano com IDs de catálogo e porções estruturadas.
5. A validação em código verifica ingredientes e totais antes da persistência.
6. O Guardião pode auxiliar e explicar; sua resposta não substitui políticas.
7. O web-app consulta execuções demoradas por ID; streaming pode ser adicionado.

Na troca de um item, preservar os demais itens e revalidar refeição e totais
relevantes do plano. Usar versão do plano para impedir sobrescrita concorrente.
Correções têm tentativas limitadas; a falta de candidatos válidos deve ser explícita.

## Dados e responsabilidade

Inicialmente pode haver uma instância PostgreSQL com schemas e permissões separados.
O Next.js/Drizzle continua dono de usuários, perfil e preferências. O backend Python
será dono de catálogo, planos, execuções e feedback, com migrações próprias. Não usar
dois mecanismos de migração para as mesmas tabelas. Alterações de restrições devem
invalidar ou exigir revalidação de planos e snapshots anteriores.

Preferências flexíveis podem usar JSONB. Restrições críticas e ingredientes precisam
de estrutura validável. Busca vetorial é opcional e não comprova equivalência
nutricional. O catálogo precisa tratar informações desconhecidas; SQL não garante
segurança quando os dados estão incompletos. Especificar regras com responsáveis
do domínio antes de utilizá-las em recomendações reais.

Registrar exposição, escolha, troca e avaliação como eventos distintos. Uma troca
não equivale automaticamente a rejeição. Treinamento será offline e versionado;
inferência usa um modelo publicado. Sem dados suficientes, usar baseline por regras.
Pesos e datasets grandes ficam em armazenamento externo, com referências de versão.
Minimizar dados pessoais enviados aos modelos e evitar registrá-los em logs.

## Ferramentas e contratos futuros

pnpm administra o workspace TypeScript. `packages/agents/agent-planejador` possui
`pyproject.toml` e `uv.lock`; `packages/agents/agent-guardiao` possui seu próprio
`pyproject.toml`. A imagem Django instala ambos como dependências Python locais,
incluindo o extra LLM. Ambientes locais da API devem instalar os mesmos pacotes;
não há dependência de `packages/recommendation`.

Os schemas da API serão a origem do OpenAPI em `contracts/`, do qual será gerado o
cliente em `packages/ai-client`. A CI deverá detectar divergências. Fila e worker
precisarão de persistência de progresso, idempotência, timeout e retries limitados.
Um serviço separado de inferência só será necessário conforme hardware e escala.

## Arquitetura interna atual do web-app

Os caminhos abaixo são relativos a `apps/web`.

The backend follows Clean Architecture. `domain` owns entities, value objects, errors, and repository contracts. `application` orchestrates domain objects. `infrastructure` implements technical concerns such as Drizzle and PostgreSQL. `presentation` adapts validated input to application services. `composition-root.ts` creates concrete dependencies.

```mermaid
flowchart LR
  UI --> Action[Server Action]
  Action --> Controller
  Controller --> ApplicationService[Application Service]
  ApplicationService --> RepositoryInterface[Repository Interface]
  InfrastructureRepository[Infrastructure Repository] --> Drizzle --> PostgreSQL
  ApplicationService --> RepositoryInterface
  InfrastructureRepository -.implements.-> RepositoryInterface
```

Frontend components use Atomic Design: atoms are reusable primitives, molecules compose atoms, organisms compose larger shared sections, and `features` own product-specific UI. Client features call Server Actions; they never import infrastructure or access the database.

Allowed imports: application â†’ domain; infrastructure â†’ application/domain; presentation â†’ application/domain types. Forbidden imports include domain â†’ Next.js/Drizzle/React, application â†’ PostgreSQL, and frontend â†’ infrastructure. Create an abstraction only when two real consumers need the same stable contract.

Server Action flow: form â†’ Zod validation â†’ controller â†’ application service â†’ repository interface â†’ Drizzle implementation. Drizzle schemas live in infrastructure and migrations are generated into `apps/web/drizzle/`.
