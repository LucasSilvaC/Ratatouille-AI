import type { DocBlock, IDocSection } from "../documentation.types";

const SCREEN_DIR = "/docs/telas";

/** Captura de tela em 1440 × 900, o tamanho usado na maioria dos prints. */
function screen(file: string, alt: string, caption: string): DocBlock {
  return { kind: "image", src: `${SCREEN_DIR}/${file}`, alt, width: 1440, height: 900, caption };
}

export const screenSections: readonly IDocSection[] = [
  {
    slug: "telas-acesso",
    title: "Acesso e conta",
    category: "telas",
    status: "implementado",
    summary:
      "Entrar, criar conta e redefinir a senha: as três telas públicas que levam ao planejamento.",
    blocks: [
      {
        kind: "paragraph",
        text: "Todas as telas do app exigem sessão, exceto estas três e a própria documentação. Quem abre qualquer outra rota sem estar autenticado volta para **Entrar**. As capturas desta categoria foram tiradas do app rodando localmente, com a conta de teste.",
      },
      { kind: "heading", id: "entrar", text: "Entrar" },
      screen(
        "login.jpg",
        "Tela de login: cartão central com logotipo, campos de nome de usuário e senha, botão Entrar e links Esqueci a senha e Criar conta, sobre a ilustração de uma cozinha com o ratinho chef.",
        "Tela de login sobre a ilustração da cozinha.",
      ),
      {
        kind: "list",
        items: [
          "O acesso usa **nome de usuário** e **senha**; o ícone de olho mostra ou oculta a senha.",
          "Com credenciais válidas, o app abre o **Início** com o planejamento da semana.",
          "Usuário ou senha errados mostram o aviso *Nome de usuário ou senha incorretos.* no próprio cartão.",
        ],
      },
      { kind: "heading", id: "criar-conta", text: "Criar conta" },
      screen(
        "cadastro-conta.jpg",
        "Tela Crie sua conta: campos de nome de usuário, e-mail e senha com no mínimo 8 caracteres, botão Criar conta e link Já tem uma conta? Entrar.",
        "Cadastro de conta: usuário, e-mail e senha.",
      ),
      {
        kind: "paragraph",
        text: "A conta pede só o necessário para entrar: usuário, e-mail e uma senha de pelo menos 8 caracteres. Os dados do corpo, da rotina e das restrições ficam para o **Perfil alimentar**, preenchido depois do primeiro acesso.",
      },
      { kind: "heading", id: "redefinir-senha", text: "Redefinir senha" },
      screen(
        "redefinir-senha.jpg",
        "Tela Redefina sua senha: campo de e-mail, botão Enviar link e link Voltar para entrar.",
        "Pedido de redefinição de senha pelo e-mail da conta.",
      ),
      {
        kind: "paragraph",
        text: "Pelo link **Esqueci a senha**, o usuário informa o e-mail da conta e toca em **Enviar link** para receber o link de redefinição; **Voltar para entrar** retorna ao login.",
      },
    ],
  },
  {
    slug: "telas-inicio",
    title: "Início e semana",
    category: "telas",
    status: "implementado",
    summary:
      "A tela principal: próxima refeição, o prato do dia, a troca de alimentos, a grade da semana e as preferências.",
    blocks: [
      { kind: "heading", id: "boas-vindas", text: "Boas-vindas e próxima refeição" },
      screen(
        "inicio.jpg",
        "Início: faixa vermelha com a saudação Olá, Lucas!, botões Ver minha semana e Meu perfil alimentar e, à direita, o cartão Próxima refeição com o prato ilustrado do jantar, horário, calorias, alimentos e o botão Ver no meu prato.",
        "Início com a saudação e o cartão da próxima refeição.",
      ),
      {
        kind: "list",
        items: [
          "O cabeçalho traz os atalhos **Ver minha semana**, **Meu perfil alimentar** e **Sair da conta**.",
          "O cartão **Próxima refeição** mostra quanto falta para ela, o horário, as calorias e os alimentos, com um prato ilustrado.",
          "**Ver no meu prato** rola até o dia de hoje e já abre essa refeição.",
        ],
      },
      { kind: "heading", id: "hoje-no-prato", text: "Hoje no seu prato" },
      {
        kind: "image",
        src: `${SCREEN_DIR}/hoje-no-prato.jpg`,
        alt: "Painel Hoje no seu prato: data, total de 2.637 kcal planejadas frente à meta do dia, barra de progresso e três cartões recolhidos — café da manhã, almoço e jantar — com horário, calorias e os alimentos.",
        width: 1376,
        height: 319,
        caption: "Resumo do dia: calorias planejadas, meta e as refeições.",
      },
      {
        kind: "paragraph",
        text: "O painel compara as calorias planejadas com a **meta do dia**, calculada pelo Guardião a partir do perfil. Cada refeição aparece como um cartão com horário, calorias e os alimentos em ícones; **Editar perfil alimentar** leva ao formulário.",
      },
      screen(
        "refeicao-detalhe.jpg",
        "Cartão do jantar aberto, listando cada alimento com a descrição completa da tabela TBCA e um botão de troca ao lado; abaixo, a nota Primeira sugestão do planejador.",
        "Refeição aberta: cada alimento com sua descrição e o botão de troca.",
      ),
      {
        kind: "paragraph",
        text: "Ao abrir um cartão, cada alimento mostra a descrição completa da base nutricional. O rodapé indica a origem da combinação, como *Primeira sugestão do planejador*.",
      },
      { kind: "heading", id: "troca", text: "Trocar um alimento" },
      screen(
        "troca-alimento.jpg",
        "Diálogo Substituir Ovo: mostra o alimento atual e quatro alternativas em cartões, cada uma com o motivo — mesma gaveta do mapa ou gaveta a 1 casa no mapa, perfil nutricional parecido — e o botão Aplicar troca; no rodapé, Buscar outras opções e Cancelar.",
        "Troca de alimento com alternativas vindas do mapa nutricional (SOM).",
      ),
      {
        kind: "list",
        items: [
          "O botão de troca abre alternativas com **perfil nutricional parecido**, vindas do mapa da rede neural SOM: primeiro a mesma gaveta, depois as vizinhas.",
          "Só aparecem alimentos que respeitam as restrições do perfil; se nenhum respeitar, o diálogo avisa em vez de sugerir.",
          "A troca só é salva ao clicar em **Aplicar troca**, depois de validada no servidor. **Buscar outras opções** traz novas alternativas e **Cancelar** mantém o alimento atual.",
        ],
      },
      { kind: "heading", id: "semana", text: "Planejamento semanal" },
      screen(
        "semana.jpg",
        "Calendário de dezembro com a semana atual destacada e atalhos para Formulário alimentar, Ingredientes e Novos ingredientes; ao lado, a grade de 14 a 20 de dezembro com filtros Todas, Café da manhã, Almoço e Jantar e uma célula por refeição e dia, com ícones, alimentos e calorias.",
        "Calendário e grade da semana, com filtro por refeição.",
      ),
      {
        kind: "list",
        items: [
          "O **calendário** escolhe a semana exibida; as setas e o botão **Hoje** navegam entre semanas.",
          "Os filtros **Todas**, **Café da manhã**, **Almoço** e **Jantar** limitam as linhas da grade.",
          "Cada célula mostra os alimentos e as calorias da refeição; tocar nela abre os detalhes daquele dia.",
          "Ao escolher um dia ainda sem plano, o app pergunta **Preparar planejamento do dia?** antes de gerar: as escolhas daquele dia são substituídas e os outros dias, preservados.",
        ],
      },
      { kind: "heading", id: "preferencias", text: "Ajustar preferências" },
      screen(
        "preferencias.jpg",
        "Diálogo Ajustar minhas preferências: listas Fora do seu cardápio e Para aparecer menos, link Consultar metas e faixas nutricionais e o formulário O que você deseja ajustar? com as opções Evitar um alimento (veto) e Ver um alimento com menor frequência e o campo Alimento.",
        "Preferências: vetar um alimento ou vê-lo com menos frequência.",
      ),
      {
        kind: "list",
        items: [
          "**Evitar um alimento (veto)** tira o alimento das próximas gerações; **Ver com menor frequência** mantém o alimento permitido, só mais raro.",
          "As listas **Fora do seu cardápio** e **Para aparecer menos** mostram o que já foi ajustado; tocar num item mostra o motivo.",
          "Toda alteração passa por **Revisar alteração** antes de valer. As restrições obrigatórias do perfil continuam preservadas.",
          "**Consultar metas e faixas nutricionais** mostra as metas usadas pelo Planejador.",
        ],
      },
    ],
  },
  {
    slug: "telas-perfil",
    title: "Perfil alimentar",
    category: "telas",
    status: "implementado",
    summary:
      "O formulário que alimenta o Guardião: dados pessoais, corpo, rotina, restrições e preferências.",
    blocks: [
      { kind: "heading", id: "analise", text: "Análise do Guardião" },
      screen(
        "formulario.jpg",
        "Tela Seu perfil alimentar: cartão Análise do seu perfil com PERMITIDO — Planejamento permitido, status ATENDE, resultado com IMC calculado e o recolhível Fontes e evidências da análise; abaixo começa a seção Sobre você e, fixa no rodapé, a barra com Salvar perfil e Salvar e gerar semana (7 dias).",
        "Topo do formulário com a análise do Guardião e a barra de ações fixa.",
      ),
      {
        kind: "list",
        items: [
          "O cartão **Análise do seu perfil** mostra a decisão do Guardião (por exemplo, *PERMITIDO — Planejamento permitido*), o resultado e as **fontes e evidências** consultadas na Nutripédia.",
          "A barra fixa no rodapé resume o estado do formulário e oferece **Salvar perfil** ou **Salvar e gerar semana (7 dias)**.",
          "A análise roda no servidor a cada salvamento; o texto lembra que o resultado não substitui acompanhamento profissional.",
        ],
      },
      { kind: "heading", id: "secoes", text: "Seções do formulário" },
      {
        kind: "table",
        columns: ["Seção", "O que pede", "Para que serve"],
        rows: [
          [
            "Sobre você",
            "Nome, pronome, data de nascimento, região",
            "Idade e alimentos típicos da região",
          ],
          [
            "Dados corporais",
            "Altura, peso, sexo biológico, gestação e amamentação",
            "Gasto de energia diário e metas",
          ],
          [
            "Rotina e energia",
            "Nível de atividade física e refeições do dia",
            "Calorias e quantas refeições montar",
          ],
          [
            "Restrições",
            "Alergias, intolerâncias, condições de saúde, combinações a evitar",
            "Regras que o cardápio nunca quebra",
          ],
          [
            "Preferências",
            "Estilo alimentar e alimentos de que não gosta",
            "Gosto pessoal, sem caráter de restrição",
          ],
        ],
      },
      { kind: "heading", id: "rotina", text: "Rotina e energia" },
      {
        kind: "image",
        src: `${SCREEN_DIR}/formulario-rotina.jpg`,
        alt: "Seção Rotina e energia: faixa colorida de nível de atividade com o marcador em Moderado, botões Sedentário, Leve, Moderado e Vigoroso e, abaixo, Refeições do dia com atalhos 3 e 5 refeições e cinco pratos em arco — café da manhã, lanche da manhã, almoço, lanche da tarde e jantar.",
        width: 896,
        height: 741,
        caption: "Nível de atividade e as refeições do dia.",
      },
      {
        kind: "paragraph",
        text: "O nível de atividade pode ser arrastado na faixa ou escolhido nos botões, com uma descrição de exemplo para cada um. Em **Refeições do dia**, o usuário toca nos pratos que costuma comer ou usa os atalhos **3 refeições** e **5 refeições**.",
      },
      { kind: "heading", id: "restricoes", text: "Restrições" },
      {
        kind: "image",
        src: `${SCREEN_DIR}/formulario-restricoes.jpg`,
        alt: "Seção Restrições: caixas de seleção de alergias, campo Outra alergia, aviso amarelo sobre contaminação cruzada, intolerâncias, condições de saúde diagnosticadas e combinações a evitar no mesmo prato.",
        width: 896,
        height: 1344,
        caption: "Alergias, intolerâncias, condições de saúde e combinações a evitar.",
        narrow: true,
      },
      {
        kind: "callout",
        tone: "warning",
        title: "Restrição não é preferência",
        text: "O que é marcado aqui vira regra obrigatória: o Guardião avalia cada item e o Planejador nunca inclui um alimento proibido. Condições de saúde devem ser apenas diagnósticos confirmados por profissional.",
      },
    ],
  },
  {
    slug: "telas-ingredientes",
    title: "Ingredientes",
    category: "telas",
    status: "implementado",
    summary: "O catálogo de alimentos do banco e a busca de produtos novos no Open Food Facts.",
    blocks: [
      { kind: "heading", id: "catalogo", text: "Catálogo de ingredientes" },
      screen(
        "ingredientes.jpg",
        "Tela Ingredientes: botão Novo ingrediente, filtros Busca, Código exato e Classe com botões Buscar e Limpar, contador de 5668 ingredientes encontrados, alternância entre Tabela e Cartões e a tabela com ingrediente, classe e código.",
        "Catálogo com busca por descrição, código ou classe.",
      ),
      {
        kind: "list",
        items: [
          "Busca livre por descrição, **código exato** (como `C0001A`) ou filtro por **classe** de alimento.",
          "O contador mostra quantos ingredientes atendem aos filtros; os resultados são paginados.",
          "**Novo ingrediente** cadastra um alimento no catálogo.",
        ],
      },
      screen(
        "ingredientes-detalhe.jpg",
        "Linha da tabela aberta mostrando a descrição completa, o código A0105N, a classe Alimentos para fins especiais e os botões Editar e Excluir.",
        "Linha aberta com detalhes e as ações Editar e Excluir.",
      ),
      screen(
        "ingredientes-cartoes.jpg",
        "Catálogo de ingredientes na visualização em cartões.",
        "A mesma lista na visualização em cartões.",
      ),
      { kind: "heading", id: "novos", text: "Novos ingredientes" },
      screen(
        "novos-ingredientes-busca.jpg",
        "Tela Novos ingredientes: campo Nome ou marca com aveia, filtros Classificação NOVA e Tabela nutricional, e cartões de resultado com nome do produto, marca, selos NOVA e Com dados nutricionais.",
        "Busca de produtos no Open Food Facts.",
      ),
      {
        kind: "list",
        items: [
          "Consulta produtos industrializados no **Open Food Facts** por nome ou marca.",
          "Os filtros limitam a produtos com **classificação NOVA** ou **tabela nutricional** disponível.",
          "Cada cartão mostra o grau de processamento (NOVA 1 a 4) e se há dados nutricionais; a seta abre o produto na fonte.",
        ],
      },
      {
        kind: "callout",
        tone: "info",
        text: "Esta busca depende do serviço externo do Open Food Facts; se ele não responder, a tela pede para tentar novamente em instantes e o restante do app continua funcionando.",
      },
    ],
  },
  {
    slug: "telas-celular",
    title: "No celular",
    category: "telas",
    status: "implementado",
    summary: "O mesmo fluxo em telas pequenas: cabeçalho compacto e refeições empilhadas.",
    blocks: [
      {
        kind: "paragraph",
        text: "O layout é responsivo: no celular, os atalhos do cabeçalho ficam num menu, o cartão da próxima refeição desce para baixo da saudação e as refeições do dia são empilhadas. A grade da semana vira uma lista por dia.",
      },
      {
        kind: "image",
        src: `${SCREEN_DIR}/mobile-inicio.jpg`,
        alt: "Início no celular: cabeçalho com o logotipo e o botão de menu, a saudação, os botões Ver minha semana e Meu perfil alimentar empilhados e, abaixo, o cartão Próxima refeição.",
        width: 780,
        height: 1688,
        caption: "Início no celular.",
        narrow: true,
      },
      {
        kind: "image",
        src: `${SCREEN_DIR}/mobile-hoje.jpg`,
        alt: "Hoje no seu prato no celular: botão Ajustar minhas preferências em largura total, total de calorias e os cartões de café da manhã, almoço e jantar empilhados.",
        width: 780,
        height: 1688,
        caption: "Refeições do dia empilhadas.",
        narrow: true,
      },
    ],
  },
];
