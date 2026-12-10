import type {
  GrupoAlimento,
  MetodoEnergia,
  PoliticaPlanejador,
  RefeicaoChave,
  RefeicaoProgramada,
  RegiaoBrasil,
  TipoNaoMisturar,
} from "./planning.types";

export type NivelAtividade = "inativo" | "pouco_ativo" | "ativo" | "muito_ativo";

export interface PalFaixa {
  min: number;
  max: number;
  nome: string;
  atividade: NivelAtividade;
  desc: string;
}

export const PAL_FAIXAS: readonly PalFaixa[] = [
  {
    min: 1.4,
    max: 1.54,
    nome: "Sedentário",
    atividade: "inativo",
    desc: "Trabalho sentado, deslocamento de carro/ônibus, sem exercício.",
  },
  {
    min: 1.55,
    max: 1.69,
    nome: "Leve",
    atividade: "pouco_ativo",
    desc: "Sentado ou em pé no trabalho, caminhadas curtas, exercício leve ocasional.",
  },
  {
    min: 1.7,
    max: 1.99,
    nome: "Moderado",
    atividade: "ativo",
    desc: "Trabalho em pé ou carregando peso, ou cerca de 1 h/dia de exercício moderado.",
  },
  {
    min: 2.0,
    max: 2.4,
    nome: "Vigoroso",
    atividade: "muito_ativo",
    desc: "Trabalho braçal pesado ou treino intenso diário (2 h ou mais).",
  },
];

export function faixaPal(valor: number): PalFaixa {
  return (
    PAL_FAIXAS.find((faixa) => valor <= faixa.max + 1e-9) ?? PAL_FAIXAS[PAL_FAIXAS.length - 1]!
  );
}

export const PAL_MIN = PAL_FAIXAS[0]!.min;
export const PAL_MAX = PAL_FAIXAS[PAL_FAIXAS.length - 1]!.max;

/** Position of a PAL value along the scale, from 0 to 100. */
export function percentualPal(valor: number): number {
  const ratio = (valor - PAL_MIN) / (PAL_MAX - PAL_MIN);
  return Math.min(100, Math.max(0, ratio * 100));
}

/** Representative value of a band, used when the user picks the band instead of dragging. */
export function valorCentralPal(faixa: PalFaixa): number {
  return Math.round(((faixa.min + faixa.max) / 2) * 100) / 100;
}

export const REGIOES: readonly RegiaoBrasil[] = [
  "Brasil",
  "Norte",
  "Nordeste",
  "Centro-Oeste",
  "Sudeste",
  "Sul",
];

export const PRONOMES: readonly { id: string; label: string }[] = [
  { id: "", label: "Prefiro não informar" },
  { id: "ela/dela", label: "ela/dela" },
  { id: "ele/dele", label: "ele/dele" },
  { id: "elu/delu", label: "elu/delu" },
];

export interface RegraCatalogo {
  id: string;
  label: string;
  restricoes: readonly string[];
  aviso?: string;
}

export const ESTILOS: readonly RegraCatalogo[] = [
  { id: "onivora", label: "Onívora", restricoes: [] },
  { id: "semivegetariana", label: "Semivegetariana", restricoes: ["sem_carne_vermelha"] },
  { id: "ovolactovegetariana", label: "Ovolactovegetariana", restricoes: ["vegetariano"] },
  {
    id: "lactovegetariana",
    label: "Lactovegetariana",
    restricoes: ["vegetariano", "alergia_ovo"],
    aviso: "Lactovegetariana usa alergia_ovo para excluir ovo.",
  },
  { id: "vegana", label: "Vegana", restricoes: ["vegano"] },
  { id: "pescetariana", label: "Pescetariana", restricoes: ["pescetariano"] },
  {
    id: "mediterranea",
    label: "Mediterrânea",
    restricoes: [],
    aviso: "Mediterrânea é padrão alimentar e não gera exclusão automática.",
  },
];

export const ALERGIAS: readonly RegraCatalogo[] = [
  { id: "ovo", label: "Ovo", restricoes: ["alergia_ovo"] },
  { id: "leite", label: "Leite (APLV)", restricoes: ["alergia_leite"] },
  { id: "amendoim", label: "Amendoim", restricoes: ["alergia_amendoim"] },
  { id: "soja", label: "Soja", restricoes: ["alergia_soja"] },
  { id: "peixe", label: "Peixes", restricoes: ["alergia_peixe"] },
  { id: "crustaceos", label: "Crustáceos", restricoes: ["alergia_crustaceos"] },
  { id: "gergelim", label: "Gergelim (sésamo)", restricoes: ["alergia_gergelim"] },
  {
    id: "trigo",
    label: "Trigo",
    restricoes: ["celiaco"],
    aviso: "Alergia a cereal mapeada para celiaco (exclui todo glúten).",
  },
  {
    id: "centeio",
    label: "Centeio",
    restricoes: ["celiaco"],
    aviso: "Alergia a cereal mapeada para celiaco (exclui todo glúten).",
  },
  {
    id: "cevada",
    label: "Cevada",
    restricoes: ["celiaco"],
    aviso: "Alergia a cereal mapeada para celiaco (exclui todo glúten).",
  },
  {
    id: "aveia",
    label: "Aveia",
    restricoes: ["celiaco"],
    aviso: "Alergia a cereal mapeada para celiaco (exclui todo glúten).",
  },
  { id: "amendoa", label: "Amêndoa", restricoes: ["alergia_castanhas"] },
  { id: "avela", label: "Avelã", restricoes: ["alergia_castanhas"] },
  { id: "caju", label: "Castanha-de-caju", restricoes: ["alergia_castanhas"] },
  { id: "castanha_para", label: "Castanha-do-Brasil", restricoes: ["alergia_castanhas"] },
  { id: "macadamia", label: "Macadâmia", restricoes: ["alergia_castanhas"] },
  { id: "noz", label: "Noz", restricoes: ["alergia_castanhas"] },
  { id: "peca", label: "Pecã", restricoes: ["alergia_castanhas"] },
  { id: "pistache", label: "Pistache", restricoes: ["alergia_castanhas"] },
  { id: "pinoli", label: "Pinoli", restricoes: ["alergia_castanhas"] },
];

export const INTOLERANCIAS: readonly RegraCatalogo[] = [
  { id: "lactose", label: "Lactose", restricoes: ["sem_lactose"] },
  {
    id: "gluten",
    label: "Glúten",
    restricoes: ["celiaco"],
    aviso: "Intolerância ao glúten usa celiaco (exclui todo glúten).",
  },
  { id: "frutose", label: "Frutose", restricoes: ["sem_frutose"] },
  { id: "sacarose", label: "Sacarose", restricoes: ["sem_sacarose"] },
  { id: "frutos_do_mar", label: "Frutos do mar", restricoes: ["sem_frutos_do_mar"] },
  { id: "corantes", label: "Corantes alimentícios", restricoes: ["sem_corantes"] },
  { id: "porco", label: "Carne de porco", restricoes: ["sem_porco"] },
];

export interface CondicaoCatalogo {
  id: string;
  label: string;
  status: "ATENDE" | "PARCIAL" | "NAO";
  restricoes?: readonly string[];
}

export const CONDICOES: readonly CondicaoCatalogo[] = [
  { id: "celiaca", label: "Doença celíaca", status: "PARCIAL", restricoes: ["celiaco"] },
  { id: "dm2", label: "Diabetes tipo 2 / pré-diabetes", status: "ATENDE" },
  { id: "dm1", label: "Diabetes tipo 1", status: "NAO" },
  { id: "dm_gest", label: "Diabetes gestacional", status: "NAO" },
  { id: "has", label: "Hipertensão", status: "ATENDE" },
  { id: "dislip", label: "Dislipidemia", status: "ATENDE" },
  { id: "drc", label: "Doença renal crônica", status: "NAO" },
  { id: "litiase", label: "Cálculo renal", status: "PARCIAL" },
  { id: "drge", label: "Refluxo (DRGE)", status: "ATENDE" },
  { id: "sii", label: "Intestino irritável (SII)", status: "PARCIAL" },
  { id: "crohn", label: "Doença de Crohn", status: "NAO" },
  { id: "rcu", label: "Retocolite ulcerativa", status: "NAO" },
  { id: "diverticulose", label: "Diverticulose sem crise", status: "ATENDE" },
  { id: "diverticulite", label: "Diverticulite aguda", status: "NAO" },
  { id: "pancreatite", label: "Pancreatite", status: "NAO" },
  { id: "esteatose", label: "Esteatose hepática", status: "PARCIAL" },
  { id: "cirrose", label: "Cirrose", status: "NAO" },
  { id: "anemia", label: "Anemia ferropriva", status: "PARCIAL" },
  { id: "pku", label: "Fenilcetonúria", status: "NAO" },
  { id: "fc", label: "Fibrose cística", status: "NAO" },
  { id: "ta", label: "Transtorno alimentar", status: "NAO" },
  { id: "disfagia", label: "Disfagia", status: "NAO" },
  { id: "bariatrica", label: "Pós-bariátrica", status: "NAO" },
  { id: "ic", label: "Insuficiência cardíaca", status: "NAO" },
  { id: "gota", label: "Gota / ácido úrico alto", status: "PARCIAL" },
];

export type RefeicaoCadastroId = "cafe" | "lanche_manha" | "almoco" | "lanche_tarde" | "jantar";

export const REFEICOES_CADASTRO: readonly { id: RefeicaoCadastroId; label: string }[] = [
  { id: "cafe", label: "Café da manhã" },
  { id: "lanche_manha", label: "Lanche da manhã" },
  { id: "almoco", label: "Almoço" },
  { id: "lanche_tarde", label: "Lanche da tarde" },
  { id: "jantar", label: "Jantar" },
];

export const REFEICOES_CADASTRO_PARA_AGENTE: Record<string, RefeicaoProgramada> = {
  cafe: "cafe_da_manha",
  lanche_manha: "lanche_da_manha",
  almoco: "almoco",
  lanche_tarde: "lanche_da_tarde",
  jantar: "jantar",
};

export const REFEICOES_PRINCIPAIS_IDS = ["cafe", "almoco", "jantar"] as const;
export const REFEICOES_COMPLETAS_IDS = [
  "cafe",
  "lanche_manha",
  "almoco",
  "lanche_tarde",
  "jantar",
] as const;

export type PlanoRefeicoes = "principais" | "completas" | "incompleto";

/** Which meal plan a selection forms; the Guardian accepts only the 3 main or all 5 meals. */
export function classificarRefeicoes(ids: readonly string[]): PlanoRefeicoes {
  const escolhidas = new Set(ids);
  const formaPlano = (alvo: readonly string[]) =>
    escolhidas.size === alvo.length && alvo.every((id) => escolhidas.has(id));
  if (formaPlano(REFEICOES_PRINCIPAIS_IDS)) return "principais";
  if (formaPlano(REFEICOES_COMPLETAS_IDS)) return "completas";
  return "incompleto";
}

export const NAO_MISTURAR_PARES: readonly {
  id: string;
  label: string;
  par: [TipoNaoMisturar, TipoNaoMisturar];
}[] = [
  { id: "carne-laticinio", label: "Carne + Laticínio", par: ["carne", "laticinio"] },
  { id: "ave-laticinio", label: "Ave + Laticínio", par: ["ave", "laticinio"] },
  { id: "peixe-laticinio", label: "Peixe + Laticínio", par: ["peixe", "laticinio"] },
  { id: "carne-peixe", label: "Carne + Peixe", par: ["carne", "peixe"] },
];

export const REFEICOES_AGENTE: readonly { key: RefeicaoChave; label: string }[] = [
  { key: "cafe_da_manha", label: "Café da manhã" },
  { key: "lanche_da_manha", label: "Lanche da manhã" },
  { key: "almoco", label: "Almoço" },
  { key: "lanche", label: "Lanche" },
  { key: "lanche_da_tarde", label: "Lanche da tarde" },
  { key: "jantar", label: "Jantar" },
];

export const GRUPOS_ALIMENTO_MAP: Record<string, GrupoAlimento> = {
  Proteína: "proteina",
  Carboidrato: "carboidrato",
  Leguminosa: "leguminosa",
  Legumes: "legumes",
  Fruta: "fruta",
  proteina: "proteina",
  carboidrato: "carboidrato",
  leguminosa: "leguminosa",
  legumes: "legumes",
  fruta: "fruta",
};

/** Energy method is not user-selectable: the web app always uses Anjos (TMB × PAL). */
export const METODO_ENERGIA_PADRAO: MetodoEnergia = "anjos";

export const POLITICAS_PLANEJADOR: readonly { id: PoliticaPlanejador; label: string }[] = [
  { id: "bandit", label: "Personalizada (LinUCB)" },
  { id: "fixa", label: "Fixa (bem-estar)" },
  { id: "aleatoria", label: "Exploração variada" },
];

export const SCHEMA_RESTRICOES = new Set([
  "vegetariano",
  "vegano",
  "pescetariano",
  "sem_lactose",
  "alergia_leite",
  "alergia_ovo",
  "celiaco",
  "alergia_amendoim",
  "alergia_castanhas",
  "alergia_soja",
  "alergia_peixe",
  "alergia_crustaceos",
  "sem_carne_vermelha",
  "sem_carne_bovina",
  "sem_porco",
  "sem_frutos_do_mar",
  "sem_peixe_sem_escama",
  "sem_sangue",
  "sem_alcool",
]);

export const SINONIMOS_TEXTO_LIVRE = {
  alergia: {
    gluten: "trigo",
    trigo: "trigo",
    centeio: "centeio",
    cevada: "cevada",
    aveia: "aveia",
    gergelim: "gergelim",
    sesamo: "gergelim",
    camarao: "crustaceos",
    lagosta: "crustaceos",
    caranguejo: "crustaceos",
    crustaceo: "crustaceos",
    crustaceos: "crustaceos",
    leite: "leite",
    ovo: "ovo",
    amendoim: "amendoim",
    soja: "soja",
    peixe: "peixe",
    peixes: "peixe",
    castanha: "caju",
    caju: "caju",
    noz: "noz",
    nozes: "noz",
    amendoa: "amendoa",
    avela: "avela",
    pistache: "pistache",
    macadamia: "macadamia",
  } as Record<string, string>,
  intolerancia: {
    lactose: "lactose",
    leite: "lactose",
    gluten: "gluten",
    trigo: "gluten",
    frutose: "frutose",
    sacarose: "sacarose",
    acucar: "sacarose",
    "frutos do mar": "frutos_do_mar",
    camarao: "frutos_do_mar",
    marisco: "frutos_do_mar",
    corante: "corantes",
    corantes: "corantes",
    porco: "porco",
  } as Record<string, string>,
};

export const DISCLAIMER_ALERGIA =
  "Atenção: este planejamento exclui os ingredientes alergênicos informados no seu cadastro. Entretanto, não é possível garantir a ausência de contaminação cruzada durante a fabricação, armazenamento ou preparo dos alimentos. Verifique sempre os rótulos e os responsáveis pelo preparo.";
