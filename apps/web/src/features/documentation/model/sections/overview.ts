import type { IDocSection } from "../documentation.types";

export const overviewSections: readonly IDocSection[] = [
  {
    slug: "introducao",
    title: "Introdução",
    category: "visao-geral",
    summary:
      "O que é o RatatouilleAI, para quem ele foi pensado e qual problema de bem-estar alimentar ele ataca.",
    blocks: [
      {
        kind: "paragraph",
        text: "O RatatouilleAI é uma solução multiagente de planejamento alimentar. Ela ajuda adultos a decidir **quais ingredientes usar para cozinhar** com o que já têm em casa, de forma saudável segundo o Guia Alimentar para a População Brasileira, respeitando restrições, gostos e cultura alimentar — sem terrorismo nutricional e sem substituir o acompanhamento profissional.",
      },
      {
        kind: "stats",
        items: [
          { value: "CNV", label: "grupo responsável" },
          { value: "v2", label: "versão da documentação (04/12/2026)" },
          { value: "3", label: "agentes: Guardião, Planejador e Avaliador" },
        ],
      },
      { kind: "heading", id: "grupo", text: "Informações gerais" },
      {
        kind: "table",
        columns: ["Campo", "Valor"],
        rows: [
          ["Nome do grupo", "CNV"],
          [
            "Integrantes",
            "David Lucas Oliveira Santos, Lucas Silva De Camargo, Luís Augusto Ferreira, Marília Floriam Themer, Marcos Roberto Longhi, Natalia Onofre",
          ],
          ["Data", "04/12/2026"],
          ["Versão", "2"],
        ],
      },
      { kind: "heading", id: "publico-alvo", text: "Público-alvo" },
      { kind: "paragraph", text: "Adultos preocupados com a qualidade da própria alimentação." },
      { kind: "heading", id: "problema", text: "Problema" },
      {
        kind: "paragraph",
        text: "As pessoas não sabem quais ingredientes usar para cozinhar de um jeito que respeite quem elas são. Essa frustração costuma vir desacompanhada de ação, porque alcançar bem-estar alimentar parece caro: acompanhamento personalizado, marmitas prontas e a falta de informação para saber se a pessoa está bem nutrida afastam o cidadão desse patamar.",
      },
      {
        kind: "paragraph",
        text: "Na pesquisa de campo apareceu o “peso para digerir os alimentos”, sinal da falta de acesso a informações básicas da alimentação diária. A proposta é oferecer essas informações sem viés estético, sem complexidade e de forma pouco restritiva.",
      },
      {
        kind: "callout",
        tone: "info",
        title: "Missão",
        text: "Criar uma solução que auxilia o usuário com seu bem-estar alimentar.",
      },
      { kind: "heading", id: "big-idea", text: "Relação com a Big Idea (Bem-estar)" },
      {
        kind: "list",
        items: [
          "**Físico:** incluir mais alimentos in natura e menos ultraprocessados, seguindo o Guia Alimentar.",
          "**Mental:** reduzir o estresse de decidir o que comer todos os dias e comer sem culpa — “comer sem peso na consciência” apareceu na pesquisa.",
          "**Financeiro:** usar o que já existe na despensa, economizar com praticidade e evitar desperdício.",
        ],
      },
      { kind: "heading", id: "guiding-questions", text: "Guiding questions" },
      {
        kind: "list",
        items: [
          "Entre tantos problemas, quais são os mais importantes para focar?",
          "Como personalizar dentro do agente (rotina, resposta biológica da pessoa) e reduzir o tempo gasto?",
          "Não sendo profissionais da área, como cuidar dos dados e das respostas?",
          "Quantos agentes são necessários para a quantidade de problemas a atacar?",
          "É útil? Vai otimizar o tempo e garantir bem-estar?",
          "Existem datasets úteis? Quais são as orientações da OMS e de órgãos internacionais, e elas variam por região?",
          "Como aprender com o feedback e estimular trocas saudáveis (flexibilidade alimentar)?",
          "Como lidar com a questão financeira e com as limitações de cada pessoa?",
        ],
      },
      { kind: "heading", id: "essential-question", text: "Essential question" },
      {
        kind: "callout",
        tone: "info",
        text: "“A IA vai substituir o humano ou ampliar seu potencial?”",
      },
      { kind: "heading", id: "hipotese", text: "Hipótese do grupo" },
      {
        kind: "paragraph",
        text: "O suporte na gestão das informações e dos recursos disponíveis para alimentação, baseado no perfil do usuário, democratiza o acesso ao bem-estar alimentar ao unir três pontas antes desconectadas: **o que o usuário já tem na despensa**, **quanto ele pode gastar na semana** e **o que ele precisa para atingir uma alimentação saudável**, sem ignorar suas preferências.",
      },
    ],
  },
  {
    slug: "modelagem",
    title: "Modelagem da solução",
    category: "visao-geral",
    summary: "Business Model Canvas simplificado, objetivo geral e objetivos específicos.",
    blocks: [
      { kind: "heading", id: "canvas", text: "Business Model Canvas simplificado" },
      {
        kind: "table",
        columns: ["Elemento", "Descrição"],
        rows: [
          ["Usuário", "Adulto que se preocupa com a qualidade de sua alimentação."],
          [
            "Dor",
            "Dificuldade de manter uma alimentação saudável, acessível e compatível com a rotina, a cultura e as preferências pessoais.",
          ],
          [
            "Impacto",
            "Saúde: alimentação mais equilibrada, com mais alimentos in natura. Mental: menos estresse e logística. Emocional: sensação de controle e autocuidado, menos culpa ao comer. Financeiro: economia com praticidade e menos desperdício.",
          ],
          [
            "Riscos",
            "Uso para dietas restritivas; receita errada da LLM; terrorismo nutricional; dados pessoais; homogeneização da alimentação.",
          ],
          [
            "Hipótese",
            "Unir despensa, orçamento semanal e necessidade nutricional democratiza o bem-estar alimentar.",
          ],
        ],
      },
      { kind: "heading", id: "objetivo-geral", text: "Objetivo geral" },
      {
        kind: "paragraph",
        text: "Ajudar adultos a decidir quais ingredientes usar para cozinhar com o que já têm em casa, de forma saudável segundo o Guia Alimentar para a População Brasileira e respeitando restrições, gostos e cultura alimentar, sem terrorismo nutricional e sem substituir o acompanhamento profissional.",
      },
      { kind: "heading", id: "objetivos-especificos", text: "Objetivos específicos" },
      {
        kind: "list",
        ordered: true,
        items: [
          "Sugerir os ingredientes das refeições a partir do perfil (restrições, gostos, região).",
          "Garantir segurança e qualidade em toda sugestão: restrições alimentares são regras rígidas (veto) e todos os ingredientes são verificados por um avaliador determinístico.",
        ],
      },
      {
        kind: "callout",
        tone: "warning",
        title: "Fora de escopo",
        text: "Gestantes, lactantes e menores de 18 anos não recebem planejamento. O sistema não faz diagnóstico, prescrição nem validação clínica.",
      },
    ],
  },
  {
    slug: "arquitetura",
    title: "Arquitetura",
    category: "visao-geral",
    summary:
      "Visão geral dos agentes, matriz de colaboração, fluxograma e como os componentes do monorepo se comunicam.",
    blocks: [
      { kind: "heading", id: "agentes", text: "Visão geral dos agentes" },
      {
        kind: "table",
        columns: ["Agente", "Função principal", "Estado"],
        rows: [
          [
            "Guardião",
            "Aplica as regras de segurança: restrições alimentares e encaminhamento a profissional em condições de saúde.",
            "Implementado",
          ],
          [
            "Planejador",
            "Calcula metas e monta as refeições com ingredientes permitidos, adaptando com substituições.",
            "Implementado",
          ],
          [
            "Avaliador",
            "Veta ou aprova cada combinação, dá uma nota explicável e aprende com as escolhas (LinUCB).",
            "Implementado",
          ],
        ],
      },
      { kind: "heading", id: "fluxograma", text: "Fluxograma da solução" },
      {
        kind: "image",
        src: "/docs/fluxo-agentes.svg",
        alt: "Fluxograma: o usuário faz a triagem no cadastro, o Guardião consulta a Nutripédia (RAG) e grava pela API no banco de dados e libera o Planejador, que consulta a Nutripédia e o banco e entrega as combinações ao Avaliador.",
        width: 1000,
        height: 600,
        caption: "Fluxo entre usuário, agentes, Nutripédia (RAG) e banco de dados.",
      },
      { kind: "heading", id: "descricao-fluxo", text: "Descrição do fluxo" },
      {
        kind: "list",
        ordered: true,
        items: [
          "A pessoa faz a **triagem** no cadastro: dados corporais, rotina, gostos, alergias, intolerâncias e condições de saúde.",
          "O **Guardião** avalia o cadastro no servidor com a matriz de políticas aprovada e, quando habilitada, consulta a **Nutripédia (RAG)** para evidências. O resultado (ATENDE, PARCIAL ou BLOQUEIA) é gravado pela API.",
          "Se o cadastro for atendido, o **Planejador** calcula as metas pela DRI, consulta a despensa POF/TBCA no PostgreSQL e monta combinações em gramas.",
          "O **Avaliador** veta o que é inseguro, pontua o bem-estar e escolhe 3 opções variadas por refeição com o bandit LinUCB.",
          "A escolha da pessoa volta ao Avaliador, que atualiza o aprendizado e salva o estado na sessão cifrada.",
        ],
      },
      { kind: "heading", id: "colaboracao", text: "Matriz de colaboração" },
      {
        kind: "table",
        columns: ["Agente", "Responsabilidade", "Entrada", "Saída"],
        rows: [
          [
            "Guardião",
            "Segurança: restrições e limites de atuação",
            "Perfil (restrições) e mensagem do usuário",
            "Ingredientes proibidos; bloqueio e encaminhamento a nutricionista ou médico",
          ],
          [
            "Planejador",
            "Gerar as opções de refeição",
            "Perfil, ingredientes permitidos e motivos de rejeição (JSON)",
            "Metas da refeição, combinações com valores nutricionais (JSON)",
          ],
          [
            "Avaliador",
            "Verificar e pontuar",
            "Combinações planejadas",
            "Aprovada ou vetada, motivos, nota, explicação e nutrientes",
          ],
        ],
      },
      { kind: "heading", id: "componentes", text: "Componentes do monorepo" },
      {
        kind: "code",
        language: "text",
        code: `apps/
  web/          Next.js: interface, Server Actions e gateway para a API
  api/          Django REST: contas, catálogo, questionário e Planejador HTTP
packages/
  agents/
    agent-planejador/  motor determinístico, ferramentas, LinUCB, SOM e conversa LLM
    agent-guardiao/    Guardião, matriz de políticas, fichas e Nutripédia RAG
infra/          Compose, Dockerfiles, ambiente local e bootstrap`,
      },
      {
        kind: "paragraph",
        text: "O navegador fala apenas com o Next.js. O web-app chama a API Django por HTTP autenticado (JWT); o Django importa os pacotes Python dos agentes diretamente, fornece a despensa do PostgreSQL e persiste sessões cifradas. As LLMs (OpenAI na conversa do Planejador, Gemini na Nutripédia) são opcionais e chamadas somente pelo servidor.",
      },
      {
        kind: "callout",
        tone: "info",
        title: "Princípio de segurança",
        text: "Modelos podem sugerir e explicar, mas restrições alimentares obrigatórias são impostas em código determinístico. Nenhuma mensagem do usuário ou saída de LLM desativa um veto.",
      },
    ],
  },
];
