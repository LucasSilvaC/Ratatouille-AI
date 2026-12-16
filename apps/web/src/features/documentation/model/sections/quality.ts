import type { IDocSection } from "../documentation.types";

export const qualitySections: readonly IDocSection[] = [
  {
    slug: "metricas",
    title: "Métricas técnicas",
    category: "qualidade",
    summary:
      "Segurança, Guardião, Planejador e saída qualitativa, medidos em 15/12/2026 com a API de IA e o MLOps ligados.",
    blocks: [
      { kind: "heading", id: "como-medimos", text: "Como medimos" },
      {
        kind: "stats",
        items: [
          {
            value: "483",
            label: "testes automáticos a cada pull request; 13 formam o portão de segurança",
          },
          {
            value: "17",
            label: "cadastros de teste: estilos, alergias, intolerâncias, condições e gestação",
          },
          {
            value: "834",
            label: "escolhas simuladas: 8 usuários sintéticos por 28 dias, 840 refeições",
          },
        ],
        caption: "Três fontes de evidência, todas reproduzíveis.",
      },
      { kind: "heading", id: "seguranca", text: "Segurança" },
      {
        kind: "stats",
        items: [
          { value: "0", label: "alimentos proibidos no cardápio de quem tem a restrição" },
          { value: "16 de 17", label: "cadastros no status esperado (Corantes é recusado)" },
          { value: "0", label: "cadastros barrados pela matriz que geraram cardápio" },
        ],
        caption:
          "Portão de segurança: 8 perfis com restrição, 2 dias × 5 refeições, cada alimento conferido duas vezes; 5 perfis que devem ser barrados.",
      },
      {
        kind: "callout",
        tone: "success",
        title: "O portão achou um erro na fonte",
        text: "3 pratos marcados como veganos pela TBCA levavam leite ou mexilhão. A regra passou a conferir também o nome e os ingredientes.",
      },
      {
        kind: "heading",
        id: "guardiao",
        text: "Guardião: a LLM propõe, as nutricionistas decidem",
      },
      {
        kind: "table",
        columns: ["LLM propôs", "Nutricionistas aprovaram", "Casos"],
        rows: [
          ["NÃO ATENDE", "NÃO ATENDE", "9"],
          ["ATENDE", "ATENDE", "6"],
          ["ATENDE", "NÃO ATENDE", "6"],
          ["INCONCLUSIVO", "NÃO ATENDE", "1"],
        ],
        caption:
          "LLM sobre as 29 condições do cadastro (7 sem cobertura na bibliografia, sem proposta). 15 de 22 propostas iguais (68%); as 9 recusas da LLM estavam todas certas.",
      },
      {
        kind: "callout",
        tone: "warning",
        title: "Por que a matriz humana decide",
        text: "6 propostas da LLM liberavam uma condição que as nutricionistas mandaram barrar. Os erros foram sempre para o lado permissivo.",
      },
      { kind: "heading", id: "planejador", text: "Planejador e saída qualitativa" },
      {
        kind: "stats",
        items: [
          { value: "12 a 18", label: "alimentos diferentes por dia" },
          { value: "5,6 a 7,6", label: "grupos do Guia Alimentar por dia" },
          { value: "82–100%", label: "dos dias com os 3 marcadores saudáveis do SUS" },
          { value: "≈ 3", label: "cores no prato por dia" },
        ],
        caption:
          "Médias por persona, 8 usuários sintéticos × 28 dias; metas de variedade ainda a definir com as nutricionistas.",
      },
      {
        kind: "callout",
        tone: "warning",
        title: "0,7% das refeições ficaram sem opção",
        text: "6 de 840 refeições não tiveram opção segura: 3 almoços da persona vegana e 3 refeições da persona muito ativa. A meta é zero; falta opção na despensa ou os limites do Montador estão apertados para esses perfis.",
      },
      { kind: "heading", id: "ia", text: "Modelos de IA" },
      {
        kind: "table",
        columns: ["Componente", "Métrica principal", "Resultado"],
        rows: [
          ["Nutripédia (RAG)", "Trecho certo no top 5 (busca híbrida)", "83%"],
          ["Rede neural (SOM)", "Erro topográfico", "2,2%"],
          ["Avaliador (LinUCB)", "Acerto do gosto na semana 4", "74%"],
        ],
      },
    ],
  },
  {
    slug: "mlops",
    title: "Serviço e MLOps",
    category: "qualidade",
    summary:
      "Desempenho da API de IA, versionamento de artefatos, eventos pseudonimizados e portões de qualidade.",
    blocks: [
      {
        kind: "stats",
        items: [
          { value: "4,1 s", label: "mediana para montar o dia inteiro (p95: 8,5 s)" },
          { value: "0,23 s", label: "cadastro com o Guardião" },
          { value: "0", label: "erros 5xx em 1.524 requisições" },
        ],
        caption:
          "Tempos medidos na API de IA durante os 28 dias simulados (224 dias montados, 834 escolhas).",
      },
      { kind: "heading", id: "praticas", text: "Práticas" },
      {
        kind: "table",
        columns: ["Prática", "Como funciona"],
        rows: [
          ["Versões", "Cada sessão guarda o hash da matriz, das fichas, dos dados e dos modelos."],
          ["Estado do bandit", "Salvo a cada escolha e retomado na sessão seguinte."],
          ["Eventos", "O que foi mostrado e escolhido, só com pseudônimo."],
          ["Portões", "Testes a cada pull request e avaliação semanal do RAG na CI."],
          [
            "Reprodutibilidade",
            "SOM com semente fixa; `comparar_saidas.py` compara duas versões com as mesmas datas.",
          ],
          [
            "Retenção",
            "`limpar_sessoes_planejador` remove sessões expiradas conforme a política definida.",
          ],
        ],
      },
      { kind: "heading", id: "reproduzir", text: "Reproduzir localmente" },
      {
        kind: "code",
        language: "powershell",
        code: `python -m pytest packages/agents/agent-planejador/tests
python -m pytest packages/agents/agent-guardiao/tests
python packages/agents/agent-planejador/scripts/treinar_som.py
pnpm check`,
      },
    ],
  },
  {
    slug: "riscos",
    title: "Riscos e limitações",
    category: "qualidade",
    summary: "Riscos identificados, estratégias de mitigação, limitações atuais e próximos passos.",
    blocks: [
      { kind: "heading", id: "riscos", text: "Riscos e mitigação" },
      {
        kind: "table",
        columns: ["Risco", "Mitigação"],
        rows: [
          [
            "Uso para dietas restritivas ou condições de saúde no lugar de um profissional",
            "Guardião determinístico bloqueia condições não atendidas e encaminha a profissional; restrições são veto, não preferência.",
          ],
          [
            "Planejamento inventado pela LLM (ingrediente inexistente, quantidade absurda, violação de restrição)",
            "A LLM não toca em números; só IDs do catálogo, JSON Schema, trava do Avaliador e confirmação externa.",
          ],
          [
            "Terrorismo nutricional (culpa, foco estético)",
            "Linguagem sem culpa e foco em bem-estar, não em estética; a nota avalia metas nutricionais, não o corpo.",
          ],
          [
            "Dados pessoais",
            "Respostas seladas, sessões cifradas, eventos pseudonimizados e mínimo enviado às LLMs.",
          ],
          [
            "Homogeneização da alimentação",
            "Seleção variada por tipo de proteína, cota para novidade no LinUCB e regionalidade da POF.",
          ],
        ],
      },
      { kind: "heading", id: "limitacoes", text: "Limitações atuais" },
      {
        kind: "list",
        items: [
          "Não há validação clínica; fichas e matriz aguardam revisão contínua.",
          "A conversa com LLM ainda não está na interface web.",
          "Perfis veganos e muito ativos ainda podem ficar sem opção segura em algumas refeições.",
          "O worker assíncrono e a fila de jobs são futuros.",
        ],
      },
      { kind: "heading", id: "proximos-passos", text: "Próximos passos" },
      {
        kind: "list",
        items: [
          "Levar a conversa do Planejador para o web-app, com confirmação explícita das ações.",
          "Ampliar a despensa para eliminar refeições sem opção.",
          "Definir com as nutricionistas as metas de variedade.",
          "Worker para jobs assíncronos e monitoramento contínuo das métricas.",
        ],
      },
    ],
  },
  {
    slug: "metodologia",
    title: "Materiais e métodos",
    category: "qualidade",
    summary: "Ferramentas utilizadas, pesquisas realizadas e processo de desenvolvimento.",
    blocks: [
      { kind: "heading", id: "ferramentas", text: "Ferramentas utilizadas" },
      {
        kind: "table",
        columns: ["Categoria", "Ferramenta"],
        rows: [
          ["LLM", "OpenAI `gpt-4o-mini` (conversa do Planejador) e Gemini (Nutripédia)"],
          ["Agentes", "Motor Python próprio com executor de ferramentas e JSON Schema"],
          ["ML", "NumPy, pandas, MiniSom e Sentence Transformers"],
          ["Banco de dados", "PostgreSQL"],
          ["API", "Django REST Framework com JWT"],
          ["Front-end", "Next.js, React, Tailwind CSS e Drizzle"],
          ["Qualidade", "pytest, Vitest, Playwright, ESLint e GitHub Actions"],
        ],
      },
      { kind: "heading", id: "pesquisa", text: "Pesquisa" },
      {
        kind: "list",
        items: [
          "**De campo:** com potenciais usuários, revelou o “peso para digerir os alimentos” e a “culpa ao comer”.",
          "**Nutricional:** Guia Alimentar, classificação NOVA e DRI para metas e necessidades energéticas.",
          "**Bases de dados:** TACO, TBCA, livros do Ministério da Saúde e a base What's Cooking.",
          "**Agentes de IA:** Anthropic, *Building Effective Agents* (2024), e Wang et al., *A Survey on LLM-based Autonomous Agents* (2024).",
        ],
      },
      { kind: "heading", id: "ideacao", text: "Ideação" },
      {
        kind: "list",
        items: [
          "Personalização alimentar pelo perfil, preferências e restrições.",
          "Planejamento nutricional com metas calculadas.",
          "Segurança alimentar para condições que impedem ou exigem adaptação.",
          "Recomendação inteligente com aprendizado por reforço contextual (LinUCB).",
          "Arquitetura multiagente com responsabilidades separadas.",
        ],
      },
      { kind: "heading", id: "desenvolvimento", text: "Desenvolvimento" },
      {
        kind: "paragraph",
        text: "Trabalho em branches no GitHub com pull requests, Conventional Commits, testes automáticos em cada PR e avaliação semanal do RAG.",
      },
    ],
  },
  {
    slug: "repositorio",
    title: "Repositório",
    category: "qualidade",
    summary: "Onde está o código e como o monorepo está organizado.",
    blocks: [
      {
        kind: "paragraph",
        text: "Código-fonte: **github.com/LucasSilvaC/Ratatouille-AI**.",
      },
      {
        kind: "code",
        language: "text",
        code: `RatatouilleAI/
├── .github/        CI e templates
├── apps/           web (Next.js) e api (Django)
├── contracts/      contratos futuros
├── design/         referências visuais
├── docs/           arquitetura, apresentação e arquivo histórico
├── infra/          Compose, Dockerfiles e ambiente
├── packages/       agentes Python
├── scripts/        automação
├── specs/          especificações
├── AGENTS.md
├── package.json
└── pnpm-workspace.yaml`,
      },
      { kind: "heading", id: "comandos", text: "Comandos principais" },
      {
        kind: "code",
        language: "powershell",
        code: `pnpm install
pnpm dev          # demo local
pnpm infra:up     # stack Docker
pnpm check        # format, lint, tipos, testes e build`,
      },
    ],
  },
];
