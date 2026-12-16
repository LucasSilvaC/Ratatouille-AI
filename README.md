<div align="center">
  <img src="apps/web/public/brand/ratatouille-ai.svg" alt="Logo do RatatouilleAI: ratinho com touca de chef" width="120" height="120" />

# RatatouilleAI

**Menos indecisão na cozinha. Mais espaço para o bem-estar.**

Planejamento alimentar personalizado com alimentos brasileiros, regras determinísticas e aprendizado de preferências.

[Como funciona](#como-funciona) · [Executar o projeto](#executar-o-projeto) · [Arquitetura](docs/architecture.md) · [Documentação da solução](docs/apresentacao/docs/Entrega%202%20-%20CNV%20-%20Documenta%C3%A7%C3%A3o%20da%20Solu%C3%A7%C3%A3o%20Multiagente.docx)

</div>

## O que vamos comer hoje?

Decidir o que cozinhar envolve rotina, gostos, restrições e informação nutricional. O **RatatouilleAI** nasce para ajudar adultos a transformar essas informações em opções concretas de refeições, com ingredientes, quantidades em gramas e composição nutricional.

Desenvolvido pelo grupo **CNV**, o projeto explora como a IA pode ampliar a autonomia nas escolhas alimentares. A proposta é apoiar o bem-estar sem culpa ao comer, sem foco estético e com respeito à cultura alimentar brasileira.

O núcleo combina **Planejador, Guardião e Avaliador**: calcula metas, monta combinações, aplica restrições e aprende com as escolhas da pessoa. Uma camada opcional de linguagem natural permite conversar com as ferramentas do Planejador.

> Projeto em desenvolvimento, sem validação clínica. As sugestões não substituem acompanhamento médico ou nutricional; filtros de ingredientes não garantem ausência de alérgenos ou contaminação cruzada.

## O que torna o projeto diferente

- **Alimentos do contexto brasileiro.** Catálogo baseado na POF e na TBCA para compor refeições e consultar nutrientes.
- **Cálculos fora da LLM.** Metas energéticas, porções e nutrientes são calculados em Python. O motor funciona sem chave de IA.
- **Restrições aplicadas em código.** Ingredientes vetados e regras obrigatórias são verificados na montagem, na avaliação e nas trocas.
- **Preferências que evoluem.** O LinUCB aprende com as opções escolhidas e participa da seleção de refeições variadas.
- **Trocas por semelhança nutricional.** Um mapa auto-organizável, o SOM, busca substitutos e os submete aos filtros do perfil.
- **Resultados explicáveis.** Metas, totais, avisos e motivos de veto acompanham o planejamento; a explicação da LLM é uma camada adicional.

## Como funciona

1. **Conhecer a pessoa:** o cadastro reúne características, nível de atividade, preferências e restrições. O Guardião analisa o perfil e pode indicar cuidados, pendências ou bloqueios.
2. **Calcular as metas:** o Planejador estima as necessidades energéticas por EER 2023 ou Anjos + nível de atividade e distribui as metas em três ou cinco refeições.
3. **Montar e avaliar:** o motor combina alimentos e ajusta porções. O Avaliador aplica vetos, pontua a adequação nutricional e usa LinUCB para selecionar até três opções variadas por refeição.
4. **Escolher e adaptar:** escolhas alimentam o aprendizado; substituições passam por nova avaliação. Se nenhuma combinação satisfizer as restrições, o sistema retorna esse resultado explicitamente.

```mermaid
flowchart TD
    Perfil[Perfil e restrições] --> Guardiao[Guardião: políticas e análise]
    Guardiao --> Decisao{Perfil apto a planejar?}
    Decisao -->|Não| Avisos[Exibir pendências ou bloqueios]
    Decisao -->|Sim| Planejador[Planejador: metas e combinações]
    Catalogo[(Catálogo POF e TBCA)] --> Planejador
    Planejador --> Avaliador[Avaliador: vetos, nota e LinUCB]
    Avaliador --> Opcoes[Opções com gramas, nutrientes e avisos]
    Opcoes --> Escolha[Escolha da pessoa]
    Escolha --> Aprendizado[Atualizar preferências]
    Aprendizado --> Avaliador
    Opcoes --> SOM[Substitutos com SOM e revalidação]
```

### Papéis na solução multiagente

Os papéis descrevem responsabilidades da solução. Na implementação atual, o Avaliador e o roteamento de ferramentas fazem parte do pacote do Planejador; não são serviços independentes.

| Papel                     | Responsabilidade                                                      | Implementação atual                                                           |
| ------------------------- | --------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| **Guardião**              | Analisar o perfil, aplicar políticas e preservar avisos e pendências  | Pacote Python integrado ao Django; Nutripédia RAG opcional e consultiva       |
| **Planejador**            | Calcular metas, montar refeições e coordenar ferramentas              | Biblioteca Python, CLI e API Django autenticada                               |
| **Avaliador**             | Vetar combinações, pontuar, selecionar opções e aprender preferências | Módulos de regras nutricionais e LinUCB dentro do Planejador                  |
| **Roteamento e conversa** | Interpretar pedidos e chamar ferramentas registradas                  | Conversa Python com provedor OpenAI opcional, disponível na API e no terminal |

Na conversa, a LLM recebe instruções para usar os valores retornados pelas ferramentas. Chamadas passam por contratos JSON Schema, e ações de alteração propostas pelo modelo exigem confirmação externa. O texto livre gerado pela LLM não é validado semanticamente: a aplicação deve apresentar os resultados e avisos canônicos das ferramentas.

## O que já funciona

| Capacidade                                                  | Situação                                                                     |
| ----------------------------------------------------------- | ---------------------------------------------------------------------------- |
| Cadastro, autenticação e análise do perfil                  | Integrados entre web-app e Django                                            |
| Planejamento por dia e consulta de opções                   | Integrados ao web-app com persistência no Django                             |
| Preferências estruturadas: evitar alimentos ou vê-los menos | Disponíveis na interface, com revisão antes da alteração                     |
| Metas, avaliação, aprendizado LinUCB e substituições SOM    | Implementados no motor Python e expostos por ferramentas                     |
| Sessões do Planejador                                       | Persistidas com cifragem, titular autenticado e controle de versão no Django |
| Conversa com LLM                                            | Opcional na API Django e na CLI; ainda sem chat no web-app                   |
| Nutripédia RAG                                              | Opcional; evidências e sugestões não autorizam políticas de saúde            |

A visão descrita na entrega também contempla aproveitar alimentos disponíveis em casa e considerar orçamento. **Gestão da despensa doméstica, otimização de custos, jobs assíncronos e chat na interface permanecem como evolução.** O catálogo chamado de “despensa” no motor é uma base de alimentos, não um inventário pessoal.

## Tecnologias e arquitetura

| Camada                     | Tecnologias e abordagem                                  |
| -------------------------- | -------------------------------------------------------- |
| Interface e backend web    | Next.js, React, TypeScript, Tailwind CSS e Radix UI      |
| API                        | Django REST Framework e autenticação JWT                 |
| Motor de planejamento      | Python, NumPy, pandas, regras nutricionais e JSON Schema |
| Personalização             | LinUCB para preferências e SOM para substituições        |
| Conversa opcional          | SDK Python OpenAI sobre o executor de ferramentas        |
| Persistência               | PostgreSQL, ORM Django e Drizzle no web-app              |
| Infraestrutura e qualidade | Docker Compose, pnpm, pytest, Vitest e Playwright        |

O web-app usa Server Actions e um gateway para acessar o planejamento no Django. A API importa os pacotes Python diretamente, fornece o catálogo PostgreSQL e persiste as sessões. A CLI pode usar o catálogo CSV versionado, sem depender de servidor HTTP.

```text
apps/
  web/                       Interface e backend Next.js
  api/                       API Django: contas, catálogo, perfil e planejamento
  ai-worker/                 Estrutura documentada para jobs futuros
packages/
  agents/
    agent-planejador/        Motor, Avaliador, LinUCB, SOM, ferramentas e conversa
    agent-guardiao/          Análise do perfil, políticas e Nutripédia opcional
  ai-client/                 Cliente TypeScript gerado previsto
contracts/                   Estrutura para futuros contratos exportados e eventos
infra/                       Compose, Dockerfiles, ambiente e inicialização
docs/                        Arquitetura, guias e materiais da apresentação
```

Veja as decisões e os limites entre componentes em [Arquitetura](docs/architecture.md).

## Executar o projeto

### Stack completo com Docker

Requisitos: **Node.js 24**, **pnpm 11.10+** e **Docker com Compose**. Execute pela raiz:

```powershell
pnpm infra:up
```

O comando constrói as imagens, inicia os bancos, aplica as migrações, carrega o catálogo inicial e sobe o web-app e a API Django. Não exige instalação prévia das dependências com `pnpm install`.

Acesse o app em **http://localhost:3000**. O planejamento requer cadastro e sessão autenticada. Os padrões locais funcionam sem arquivo de ambiente; para ajustar portas e credenciais, copie `infra/.env.example` para `infra/.env` antes de iniciar. Nunca versione segredos.

### Desenvolvimento do web-app

Para executar o Next.js na máquina e manter a API e seus serviços no Docker:

```powershell
pnpm install
Copy-Item infra/.env.example infra/.env
pnpm infra:api
pnpm db:migrate
pnpm dev
```

Copie o exemplo apenas se ainda não tiver `infra/.env`. Toda configuração local fica nesse arquivo. `pnpm infra:web` inicia o web-app em contêiner, mas não a API necessária aos fluxos autenticados.

Consulte o [guia de infraestrutura](infra/README.md) para portas, configuração da API, banco e conversa opcional, e o [guia de deploy](docs/deployment.md) para implantação.

### Experimentar o Planejador sem subir o app

Em um ambiente virtual **Python 3.11+** ativo, execute pela raiz:

```powershell
python -m pip install -e "packages/agents/agent-planejador[dev]"
python -m ratatouille_agents.agents.planejador --listar-ferramentas
python -m ratatouille_agents.agents.planejador packages/agents/agent-planejador/data/entrada.exemplo.json
```

O exemplo usa um perfil demonstrativo e o catálogo distribuído com o pacote. Não precisa de PostgreSQL nem de chave de LLM. O [guia do Planejador](packages/agents/agent-planejador/README.md) detalha ferramentas, contratos JSON, memória, testes e conversa com OpenAI.

## Validação e desenvolvimento

Com as dependências correspondentes instaladas, execute pela raiz:

```powershell
# Qualidade do web-app
pnpm lint
pnpm typecheck
pnpm test:unit

# Motor Python, incluindo o catálogo versionado
python -m pytest packages/agents/agent-planejador/tests
```

`pnpm check` reúne formatação do monorepo, lint, tipos, testes unitários e build do web-app. Para testes de navegador, veja o [guia da integração frontend](docs/frontend-planning.md). A instalação e os testes do Guardião estão no [guia do pacote](packages/agents/agent-guardiao/README.md).

Os testes de software verificam regras e comportamento; não representam validação clínica ou comprovação de benefícios à saúde.

## Explore o projeto

- [Documentação da solução multiagente — Entrega 2](docs/apresentacao/docs/Entrega%202%20-%20CNV%20-%20Documenta%C3%A7%C3%A3o%20da%20Solu%C3%A7%C3%A3o%20Multiagente.docx): contexto, proposta e responsabilidades dos agentes; inclui planejamento de evolução.
- [Planejador](packages/agents/agent-planejador/README.md): cálculo, ferramentas, LinUCB, SOM e conversa.
- [Guardião e Nutripédia](packages/agents/agent-guardiao/README.md): políticas, evidências e RAG opcional.
- [API Django](apps/api/README.md): endpoints, autenticação e persistência.
- [Integração frontend](docs/frontend-planning.md): perfil, dias e preferências no web-app.
- [Infraestrutura](infra/README.md) e [arquitetura](docs/architecture.md): execução e organização técnica.
- [Apresentação](docs/apresentacao/index.html): material visual do projeto.
- [Contribuição](CONTRIBUTING.md): orientações para colaborar.

## Equipe CNV

David Lucas Oliveira Santos · Lucas Silva de Camargo · Luís Augusto Ferreira · Marília Floriam Themer · Marcos Roberto Longhi · Natalia Onofre.
