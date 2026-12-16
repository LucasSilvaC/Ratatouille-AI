import type { IDocSection } from "../documentation.types";

export const platformSections: readonly IDocSection[] = [
  {
    slug: "api-django",
    title: "API Django",
    category: "plataforma",
    status: "implementado",
    summary:
      "Django REST Framework com JWT: contas, catálogo, questionário cifrado, cadastro com Guardião e sessões do Planejador.",
    blocks: [
      {
        kind: "paragraph",
        text: "A API em `apps/api` importa os pacotes Python dos agentes diretamente — não há FastAPI nem transporte HTTP interno. Ela fornece a despensa do PostgreSQL ao motor, persiste sessões cifradas e limita cada recurso ao titular autenticado, inclusive para staff.",
      },
      { kind: "heading", id: "perfil-e-dias", text: "Cadastro e planos diários" },
      {
        kind: "table",
        columns: ["Rota", "O que faz"],
        rows: [
          [
            "`PUT /api/planejador/perfil/`",
            "Recebe o cadastro, roda o Guardião no servidor e produz a entrada canônica",
          ],
          ["`GET /api/planejador/perfil/`", "Perfil, avaliação do Guardião e metas"],
          ["`POST /api/planejador/dias/gerar/`", "Gera de 1 a 14 dias de cardápio"],
          ["`GET /api/planejador/dias/?inicio=&fim=`", "Lista os dias de um intervalo"],
          ["`/api/planejador/dias/{data}/`", "Escolher, trocar e consultar substitutos de um dia"],
        ],
      },
      { kind: "heading", id: "sessoes", text: "Sessões do Planejador" },
      {
        kind: "table",
        caption: "Rotas sob /api/planejador/sessoes/",
        columns: ["Método e caminho", "Entrada", "Resultado"],
        rows: [
          [
            "`POST /`",
            "`entrada` validada pelo schema; `data` opcional",
            "Sessão e versão inicial",
          ],
          ["`GET /{id}/`", "—", "Metadados e versão atual"],
          ["`DELETE /{id}/`", "`versao`", "Exclui a sessão"],
          [
            "`POST /{id}/executar/`",
            "`versao`, `ferramenta`, `argumentos`",
            "Envelope v1 do executor",
          ],
          [
            "`POST /{id}/mensagens/`",
            "`versao`, `mensagem`",
            "Texto, dados canônicos, avisos e ações pendentes",
          ],
          [
            "`POST /{id}/confirmacoes/`",
            "`versao`, `acao_id`",
            "Executa uma ação pendente de uso único",
          ],
        ],
      },
      { kind: "heading", id: "envelope", text: "Envelope de resultado v1" },
      {
        kind: "code",
        language: "json",
        code: `{
  "versao": "1",
  "ok": true,
  "ferramenta": "escolher",
  "dados": { "registrado": true, "refeicao": "almoco", "posicao": 0 },
  "avisos": [],
  "avisos_metas": [],
  "erro": null
}`,
      },
      { kind: "heading", id: "seguranca", text: "Segurança e limites" },
      {
        kind: "list",
        items: [
          "JWT em todas as rotas; respostas com `Cache-Control: private, no-store`.",
          "Snapshots cifrados com chave derivada de `DJANGO_SECRET_KEY`; respostas do questionário seladas via KMS.",
          "Controle de versão otimista: versão antiga ou concorrente retorna `409`.",
          "Sessões expiram em 24 horas, até 3 ativas por titular, snapshot máximo de 32 MiB.",
          "Limite de 30 pedidos/min nas rotas determinísticas e 10/min em mensagens e confirmações (`429` com `Retry-After`).",
          "Conversa com LLM desligada por padrão (`PLANEJADOR_LLM_HABILITADO`).",
          "Perfil, conversa e respostas de ferramentas não são registrados em log.",
        ],
      },
    ],
  },
  {
    slug: "base-de-conhecimento",
    title: "Base de conhecimento",
    category: "plataforma",
    status: "implementado",
    summary:
      "Fontes nutricionais, documentos de referência e o modelo de dados do catálogo e do questionário no PostgreSQL.",
    blocks: [
      { kind: "heading", id: "fontes", text: "Fontes de conhecimento" },
      {
        kind: "table",
        columns: ["Fonte", "Uso"],
        rows: [
          [
            "TBCA — Tabela Brasileira de Composição de Alimentos",
            "Composição nutricional (37 nutrientes), base do SOM e da despensa",
          ],
          [
            "POF — Pesquisa de Orçamentos Familiares (IBGE)",
            "Alimentos realmente consumidos no Brasil, por refeição",
          ],
          ["DRI 2023 e equação de Anjos", "Necessidade energética e metas de nutrientes"],
          [
            "Guia Alimentar para a População Brasileira e classificação NOVA",
            "Qualidade dos alimentos e marcadores saudáveis",
          ],
          [
            "Receitas do Ministério da Saúde/UFMG (2016, CC BY-NC-SA 4.0)",
            "97 receitas com ingredientes e modo de preparo",
          ],
          [
            "Preparações Regionais Saudáveis (Ministério da Saúde, 2010)",
            "27 receitas das 5 regiões, com informação nutricional",
          ],
          [
            "Fichas do grupo",
            "50 fichas de doenças, alergias, intolerâncias e estilos para o Guardião e a Nutripédia",
          ],
        ],
      },
      { kind: "heading", id: "tratamento", text: "Tratamento e análise" },
      {
        kind: "list",
        items: [
          "**Seleção:** alimentos da TBCA sem receitas, ligados aos itens da POF pelo `id_base`.",
          "**Limpeza:** a despensa só oferece ao motor entradas com as oito marcações de alérgenos preenchidas (0 ou 1); ferro e B12 ausentes entram como zero, sem estimativa.",
          "**Enriquecimento:** grupo NOVA, Nutri-Score, alérgenos, dietas e subtipos para a montagem.",
          "**Recuperação:** busca híbrida da Nutripédia e consulta estruturada às fichas por identificador.",
          "**Atualização:** o snapshot de catálogo fica fixo por sessão; hashes da matriz e das fichas invalidam análises antigas.",
        ],
      },
      { kind: "heading", id: "modelo-de-dados", text: "Modelo de dados" },
      {
        kind: "paragraph",
        text: "O PostgreSQL guarda o catálogo alimentar e o questionário. A comunicação com o banco passa por uma API autenticada por token; as respostas do questionário são gravadas como texto selado.",
      },
      {
        kind: "image",
        src: "/docs/modelo-de-dados.png",
        alt: "Diagrama entidade-relacionamento: catálogo alimentar com as tabelas classes, alimento, nutriente e alimento_nutrientes; questionário com auth_user, perguntas e respostas.",
        width: 1593,
        height: 756,
        caption: "Catálogo alimentar (esquerda) e questionário (direita).",
      },
      {
        kind: "callout",
        tone: "warning",
        title: "Limitações",
        text: "As fichas aguardam revisão nutricional e a matriz histórica não comprova validação clínica. Catálogos antigos podem não trazer ferro e B12.",
      },
    ],
  },
  {
    slug: "web-app",
    title: "Web-app",
    category: "plataforma",
    status: "implementado",
    summary: "Next.js com arquitetura em camadas, MVVM e Atomic Design, integrado à API Django.",
    blocks: [
      {
        kind: "paragraph",
        text: "O web-app em `apps/web` é a interface do produto: cadastro, análise do Guardião, semana planejada, troca de alimentos e preferências. Ele fala com a API Django por um gateway no servidor; o navegador nunca recebe tokens da API nem chaves de LLM.",
      },
      { kind: "heading", id: "camadas", text: "Camadas" },
      {
        kind: "table",
        columns: ["Camada", "Responsabilidade"],
        rows: [
          ["Domínio", "Tipos e regras independentes de framework"],
          ["Aplicação", "Casos de uso e portas, como o `PlanningGateway`"],
          ["Apresentação", "Server Actions, validação com Zod e cookies de sessão"],
          ["Infraestrutura", "Gateways HTTP para o Django, Drizzle e PostgreSQL"],
          ["Interface", "Features com ViewModels (hooks) e componentes atoms → pages"],
        ],
      },
      { kind: "heading", id: "fluxo", text: "Fluxo de uma tela" },
      {
        kind: "list",
        ordered: true,
        items: [
          "O componente chama um hook ViewModel.",
          "O ViewModel dispara uma Server Action.",
          "A action valida a entrada e chama o serviço de aplicação.",
          "O gateway chama `/api/planejador/...` com o token do usuário e devolve dados tipados.",
        ],
      },
      {
        kind: "callout",
        tone: "info",
        title: "Acesso",
        text: "Todas as rotas do produto exigem sessão. Esta documentação é pública e pode ser lida sem login.",
      },
    ],
  },
];
