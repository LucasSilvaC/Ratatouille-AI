# Arquitetura do RatatouilleAI

## Estado atual e destino

O monorepo contém o web-app Next.js funcional em `apps/web` e a API Django REST em `apps/api`, que atende contas, catálogo e questionários. `packages/agents/agent-planejador` implementa o Planejador determinístico, suas ferramentas nutricionais e ML clássico, migrados de `packages/recommendation`. O conteúdo anterior (Nutripédia RAG, protótipos e estrutura planejada) está isolado em `packages/agents/example`, como distribuição e namespace próprios. `recommendation` é uma camada de compatibilidade. Esses módulos Python ainda não estão integrados ao web-app; o catálogo despensa.csv está ausente. `apps/ai-api` implementa uma FastAPI temporária local para o cliente LLM TypeScript em `packages/montador-agent`; o transporte será substituído por Django. Worker e integração de IA ao produto permanecem planejados; não há validação clínica.

```text
apps/
  web/          Next.js, interface e backend do produto
  api/          Django REST Framework, contas, catálogo e questionários
  ai-api/       FastAPI temporária local do Planejador; substituir por Django
  ai-worker/    Futuros jobs assíncronos
packages/
  agents/
    agent-planejador/  Planejador, ferramentas, estado, memória e CLI
    example/           Nutripédia e conteúdo anterior isolado
  recommendation/  Imports legados que delegam ao Planejador de agents
  montador-agent/  Cliente LLM TypeScript e porta HTTP para o Planejador
  neural/       Features, treinamento, inferência e avaliação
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
    Web -. HTTP autenticado futuro .-> API[FastAPI temporária local]
    API --> Agents[agents]
    API -. importa .-> Recommendation[recommendation]
    Recommendation --> Agents
    Agents --> Tools[Ferramentas nutricionais e ML local]
    LLM[Montador LLM TypeScript] --> API[FastAPI temporária local]
    Tools -. futura porta de afinidade .-> Neural[neural]
    API -. publica jobs .-> Queue[Futura fila]
    Queue -. consome .-> Worker[Futuro worker]
    Worker -. importa .-> Agents
    Worker -. importa .-> Recommendation
    API -.-> AIDB[(Futuros dados de IA)]
    Worker -.-> AIDB
```

Linhas contínuas entre pacotes representam dependências implementadas; linhas
pontilhadas representam integrações futuras. A implementação canônica fica em
`ratatouille_agents.agents.planejador`, mapeado pelo setuptools diretamente para
`packages/agents/agent-planejador/`, sem a árvore intermediária `src/`.
Nessa raiz, `agent.py` coordena ferramentas;
`executor.py` valida chamadas por um registro fechado de JSON Schemas; `state.py`
mantém cache/opções da sessão e `memory.py` exporta/restaura preferências LinUCB.
`models/`, `prompts/` e `api/` apontam para o adaptador LLM TypeScript e a FastAPI
temporária, que executa as ferramentas pelo `ExecutorPlanejador`. A LLM não
participa das regras nutricionais. A porta `ClienteMontador` permite substituir
o transporte por Django sem alterar a orquestração da LLM. O perfil aceita idade
a partir de 18 e PAL contínuo, usando Anjos por padrão quando PAL é informado.
Uma instância pertence a uma pessoa/sessão e não oferece execução concorrente.
O namespace `ratatouille_agents_example` não é importado pelo agente principal.

Aplicações se
comunicam por HTTP ou fila. Pacotes Python são dependências instaláveis explícitas;
TypeScript não importa arquivos Python. API e worker conectam as implementações às
interfaces dos pacotes. `neural` não depende de `agents`, FastAPI ou Next.js.

No web-app, criar futuramente `AiGateway` em `application/ports` e o adaptador HTTP
em `infrastructure/ai`. Consumir o cliente TypeScript somente no backend. Manter
segredos dos provedores no Python. Autenticação entre serviços deve propagar uma
identidade verificada e cada consulta deve autorizar o acesso ao recurso.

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

pnpm administra o workspace TypeScript. `packages/agents/agent-planejador` e a compatibilidade
`packages/recommendation` possuem `pyproject.toml` e `uv.lock`; o pacote isolado
`packages/agents/example` possui seu próprio `pyproject.toml`. A dependência local
de recommendation para agents é explícita. O modelo pode ter ambiente próprio se
as dependências forem incompatíveis.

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
