import type { IDocSection } from "../documentation.types";

export const intelligenceSections: readonly IDocSection[] = [
  {
    slug: "nutripedia-rag",
    title: "Nutripédia (RAG)",
    category: "inteligencia",
    status: "opcional",
    summary:
      "Recuperação aumentada por geração sobre a bibliografia e as fichas do grupo: busca híbrida, resposta só com fontes e recusa do que não sabe.",
    blocks: [
      {
        kind: "paragraph",
        text: "A Nutripédia é o RAG do RatatouilleAI. Ela busca trechos dos PDFs da bibliografia e das fichas escritas pelo grupo e pede ao Gemini uma resposta que use **apenas** esses trechos, citando a fonte. O Guardião a consulta para obter evidências e exemplos de contaminação cruzada; ela nunca decide sozinha a política de atendimento.",
      },
      { kind: "heading", id: "pipeline", text: "Pipeline" },
      {
        kind: "list",
        ordered: true,
        items: [
          "**Ingestão:** lê os PDFs (Guia Alimentar, receitas do Ministério da Saúde, bibliografia clínica) e as fichas em Markdown.",
          "**Divisão em trechos:** blocos de 500 caracteres com sobreposição de 100; trechos de ficha carregam o prefixo da ficha.",
          "**Embeddings:** `paraphrase-multilingual-MiniLM-L12-v2` (Sentence Transformers), vetores normalizados e guardados em disco.",
          "**Cache do índice:** invalidado pelo hash do conteúdo dos PDFs/fichas e pela identidade e dimensão do modelo.",
          "**Busca híbrida:** BM25 (k1 = 1,5; b = 0,75) + busca vetorial; 20 candidatos de cada lado fundidos por Reciprocal Rank Fusion (k = 60).",
          "**Geração:** os 5 melhores trechos entram no prompt; o Gemini (`gemini-3.5-flash`, com fallback para versões lite) responde citando [n].",
        ],
      },
      {
        kind: "code",
        language: "text",
        code: `Você é um assistente de nutrição. Responda à pergunta usando APENAS os trechos abaixo.
Regras:
- Se os trechos não trouxerem a resposta, diga que a bibliografia consultada
  não cobre o assunto. Não use conhecimento de fora.
- Cite os trechos que usou pelo número entre colchetes, por exemplo [1] ou [2][4].
- Responda em português, de forma clara e direta.`,
      },
      { kind: "heading", id: "fichas", text: "Fichas de conhecimento" },
      {
        kind: "table",
        columns: ["Categoria", "Fichas"],
        rows: [
          ["Doenças", "25"],
          ["Alergias", "10"],
          ["Estilos alimentares", "8"],
          ["Intolerâncias", "7"],
        ],
      },
      { kind: "heading", id: "metricas", text: "Avaliação" },
      {
        kind: "bars",
        items: [
          {
            label: "Trecho certo no top 5 — busca híbrida",
            ratio: 0.83,
            display: "83%",
            tone: "primary",
          },
          {
            label: "Trecho certo no top 5 — busca vetorial",
            ratio: 0.77,
            display: "77%",
            tone: "muted",
          },
          { label: "Ficha certa no top 5 (100 perguntas)", ratio: 0.93, display: "93%" },
          { label: "Perguntas de fora recusadas (6 de 6)", ratio: 1, display: "100%" },
          { label: "Cobertas respondidas (26 de 30)", ratio: 0.87, display: "87%" },
          { label: "Respostas fiéis aos trechos (23 de 26)", ratio: 0.88, display: "88%" },
          { label: "Respostas com fonte citada (22 de 22)", ratio: 1, display: "100%" },
        ],
        caption:
          "36 perguntas (30 cobertas pela bibliografia, 6 de fora), antes da entrada das fichas; fidelidade julgada por LLM. Avaliação semanal na CI.",
      },
      { kind: "heading", id: "ativacao", text: "Ativação" },
      {
        kind: "paragraph",
        text: "A Nutripédia é opcional: exige os extras `rag,llm` do pacote Guardião, `GUARDIAO_RAG_HABILITADO=true` e a chave Gemini em `infra/.env`. Sem ela, o núcleo determinístico do Guardião continua funcionando.",
      },
      {
        kind: "callout",
        tone: "warning",
        title: "Limitações",
        text: "A fidelidade é julgada por LLM, as fichas aguardam revisão nutricional e a ausência de exemplos de contaminação cruzada numa ficha não significa que um alimento seja seguro.",
      },
    ],
  },
  {
    slug: "rede-neural-som",
    title: "Rede neural (SOM)",
    category: "inteligencia",
    status: "implementado",
    summary:
      "Mapa auto-organizável de Kohonen treinado na TBCA para encontrar substitutos com perfil nutricional parecido.",
    blocks: [
      {
        kind: "paragraph",
        text: "O SOM (Self-Organizing Map) é uma rede neural não supervisionada que organiza os 2.556 alimentos da TBCA numa grade 10 × 10 de neurônios (“gavetas”). Alimentos com nutrientes parecidos caem na mesma gaveta ou em gavetas vizinhas. É ele que responde a pedidos como “não tenho frango”, “não gosto de abobrinha” ou “quero variar o arroz”.",
      },
      { kind: "heading", id: "treinamento", text: "Treinamento" },
      {
        kind: "table",
        columns: ["Parâmetro", "Valor"],
        rows: [
          ["Entrada", "37 nutrientes por 100 g, normalizados por Min-Max (0 a 1)"],
          ["Alimentos", "2.556 alimentos da TBCA, sem receitas"],
          ["Grade", "10 × 10 (mapas maiores pioraram os vizinhos no teste kNN × SOM)"],
          ["Inicialização", "PCA dos pesos"],
          ["Vizinhança", "Gaussiana, sigma = 5"],
          ["Taxa de aprendizado", "0,5"],
          ["Iterações", "30.000, ordem aleatória, semente 0"],
          ["Biblioteca", "MiniSom (apenas para treinar); a inferência usa NumPy"],
        ],
      },
      {
        kind: "code",
        language: "python",
        code: `som = MiniSom(10, 10, X.shape[1], sigma=5, learning_rate=0.5,
              neighborhood_function="gaussian", random_seed=0)
som.pca_weights_init(X)
som.train(X, 30000, random_order=True)
np.savez("som_tbca.npz", pesos=som.get_weights(), ...)`,
      },
      { kind: "heading", id: "substituicao", text: "Como encontra substitutos" },
      {
        kind: "list",
        ordered: true,
        items: [
          "Cada alimento é ligado ao neurônio vencedor (BMU) pela menor distância euclidiana.",
          "Candidatos são ordenados pela distância entre gavetas no mapa e, no empate, pela distância nos 37 nutrientes.",
          "Ficam só os do mesmo grupo do prato (proteína animal ↔ leguminosa, base ↔ base), que respeitam alérgenos e dietas do perfil e que não são o próprio alimento.",
          "A troca escolhida é revalidada pela trava do Avaliador e as gramas são recalculadas.",
        ],
      },
      { kind: "heading", id: "metricas", text: "Qualidade do mapa" },
      {
        kind: "stats",
        items: [
          { value: "0,205", label: "erro de quantização" },
          { value: "2,2%", label: "erro topográfico" },
          { value: "97 de 100", label: "gavetas ocupadas" },
        ],
      },
      {
        kind: "bars",
        items: [
          { label: "Distância: substituto do SOM", ratio: 0.27, display: "0,27", tone: "primary" },
          {
            label: "Distância: qualquer alimento do grupo",
            ratio: 1,
            display: "1,00",
            tone: "muted",
          },
          {
            label: "Energia: substituto do SOM",
            ratio: 6 / 64,
            display: "6 kcal",
            tone: "primary",
          },
          {
            label: "Energia: qualquer alimento do grupo",
            ratio: 1,
            display: "64 kcal",
            tone: "muted",
          },
        ],
        caption:
          "226 alimentos ligados ao app, 5 substitutos cada; distância relativa a 5 alimentos sorteados do mesmo grupo; diferença mediana por 100 g. O substituto do SOM fica quase 4 vezes mais perto do original.",
      },
    ],
  },
  {
    slug: "aprendizado-linucb",
    title: "Aprendizado (LinUCB)",
    category: "inteligencia",
    status: "implementado",
    summary:
      "Bandit contextual que aprende o gosto de cada pessoa a partir das escolhas, equilibrando exploração e aproveitamento.",
    blocks: [
      {
        kind: "paragraph",
        text: "Cada refeição tem seu próprio modelo LinUCB por pessoa. Uma combinação vira um vetor de características; o bandit estima quanto a pessoa gostaria dela e soma um bônus de incerteza, para que alimentos novos também apareçam.",
      },
      { kind: "heading", id: "caracteristicas", text: "Vetor de características" },
      {
        kind: "list",
        items: [
          "Um indicador por subtipo de cada grupo da refeição (por exemplo, `proteína animal:frango`, `base:arroz`) e um `outro` por grupo.",
          "`frito`: se algum item é frito.",
          "`energia/meta`: energia da combinação dividida pela meta da refeição.",
          "`bem_estar`: a nota de 0 a 1 do Avaliador.",
          "`viés`: termo constante.",
        ],
      },
      {
        kind: "code",
        language: "python",
        code: `# por refeição: A = I (d×d), b = 0
theta = solve(A, b)
nota = X @ theta + 0.8 * sqrt(xᵀ A⁻¹ x) + 1.0 * bem_estar
# ao escolher: para cada opção mostrada x,
#   A += x xᵀ ;  b += recompensa * x   (1 para a escolhida, 0 para as outras)`,
      },
      { kind: "heading", id: "persistencia", text: "Persistência" },
      {
        kind: "paragraph",
        text: "O estado (matrizes `A` e vetores `b` por refeição) é salvo a cada escolha no snapshot cifrado da sessão e retomado na sessão seguinte. Estados com dimensão incompatível são ignorados com segurança.",
      },
      { kind: "heading", id: "resultado", text: "Resultado na simulação" },
      {
        kind: "bars",
        items: [
          { label: "Semana 1", ratio: 0.59, display: "59%", tone: "foreground" },
          { label: "Semana 2", ratio: 0.68, display: "68%", tone: "foreground" },
          { label: "Semana 3", ratio: 0.66, display: "66%", tone: "foreground" },
          { label: "Semana 4", ratio: 0.74, display: "74%", tone: "primary" },
        ],
        caption:
          "% das refeições em que a opção de maior nota é a mais apreciada pela persona, só onde as 3 opções diferem no gosto; 8 personas, 28 dias. Escolher ao acaso acertaria 1 em 3 (33%).",
      },
      {
        kind: "stats",
        items: [
          {
            value: "35% → 50%",
            label: "escolhas iguais à opção de maior nota: 10 primeiras → da 11ª em diante",
          },
          {
            value: "56% × 38%",
            label: "bandit contra escolha aleatória na 4ª semana (simulação anterior)",
          },
        ],
      },
    ],
  },
];
