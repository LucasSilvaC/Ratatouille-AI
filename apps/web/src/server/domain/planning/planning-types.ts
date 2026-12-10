export type RegiaoBrasil = "Brasil" | "Norte" | "Nordeste" | "Centro-Oeste" | "Sudeste" | "Sul";

export type SexoBiologico = "F" | "M";

export type MetodoEnergia = "anjos" | "eer2023";

export type PoliticaPlanejador = "bandit" | "fixa" | "aleatoria";

export type StatusGuardiao = "ATENDE" | "PARCIAL" | "BLOQUEIA";

export type RefeicaoChave =
  "cafe_da_manha" | "lanche_da_manha" | "almoco" | "lanche" | "lanche_da_tarde" | "jantar";

export type RefeicaoProgramada = Exclude<RefeicaoChave, "lanche">;

export type GrupoAlimento = "proteina" | "carboidrato" | "leguminosa" | "legumes" | "fruta";

export type TipoNaoMisturar = "carne" | "ave" | "peixe" | "frutos_do_mar" | "laticinio";

export interface CadastroForm {
  nome: string;
  pronome: string;
  data_nascimento: string;
  regiao: RegiaoBrasil;
  altura: number;
  peso: number;
  sexo: SexoBiologico;
  gestante: boolean;
  amamentando: boolean;
  pal: number;
  estilo_alimentar: string;
  alergias: string[];
  alergia_outra: string;
  intolerancias: string[];
  intolerancia_outra: string;
  condicoes_saude: string[];
  refeicoes: string[];
  nao_gosta: string;
}

export interface ItemAvaliacaoGuardiao {
  grupo: string;
  label: string;
  status: "ATENDE" | "PARCIAL" | "NAO";
  motivo: string;
}

export interface AvaliacaoGuardiao {
  status: StatusGuardiao;
  idade: number;
  pal_faixa: string;
  pendencias: string[];
  bloqueios: string[];
  motivos: string[];
  avisos: string[];
  restricoes_fora_schema: string[];
  itens: ItemAvaliacaoGuardiao[];
}

export interface MetasRefeicao {
  energia_kcal: number;
  proteina_g: number;
  carboidrato_g?: number;
  gordura_g?: number;
  fibra_g: number;
  ferro_mg?: number;
  vit_b12_mcg?: number;
  sodio_mg_max: number;
}

export interface MetasPerfil {
  energia_dia_kcal: number;
  metodo: MetodoEnergia;
  refeicoes: RefeicaoChave[];
  avisos_metas: string[];
  metas_refeicoes: Partial<Record<RefeicaoChave, MetasRefeicao>>;
}

export interface EntradaPlanejador {
  nome?: string;
  dados_dri: {
    sexo: SexoBiologico;
    idade: number;
    altura_cm: number;
    peso_kg: number;
    pal?: number;
    atividade?: string;
    metodo: MetodoEnergia;
    gestante: boolean;
    amamentando: boolean;
  };
  regiao: RegiaoBrasil;
  restricoes: string[];
  nao_misturar: [TipoNaoMisturar, TipoNaoMisturar][];
  nao_gosta: string[];
  avisos: string[];
  refeicoes?: RefeicaoProgramada[];
  refeicoes_por_dia?: 3 | 5;
}

export interface PerfilPlanejador {
  id: string;
  versao: number;
  restricoes_versao: number;
  sessao_ativa_id: string | null;
  cadastro: CadastroForm;
  nao_misturar: [TipoNaoMisturar, TipoNaoMisturar][];
  metodo: MetodoEnergia;
  avaliacao: AvaliacaoGuardiao;
  entrada: EntradaPlanejador | null;
  metas: MetasPerfil | null;
  atualizado_em: string | null;
}

export interface PerfilEnvelope {
  existe: boolean;
  perfil: PerfilPlanejador | null;
}

export interface ItemOpcao {
  grupo: string;
  codigo: string;
  alimento: string;
  gramas: number;
  porcao_tipica_g: number;
  subtipo: string;
  novidade: boolean;
}

export interface TotaisOpcao {
  energia_kcal: number;
  proteina_g: number;
  carboidrato_g: number;
  gordura_g: number;
  fibra_g: number;
  sodio_mg: number;
  ferro_mg?: number | null;
  vit_b12_mcg?: number | null;
}

export interface PercentualMeta {
  energia: number | null;
  proteina: number | null;
  carboidrato?: number | null;
  fibra: number | null;
  ferro?: number | null;
  vit_b12?: number | null;
  sodio_do_limite: number | null;
}

export interface OpcaoRefeicao {
  itens: ItemOpcao[];
  totais: TotaisOpcao;
  percentual_da_meta: PercentualMeta;
  bem_estar: number;
  nota: number;
  novidade: boolean;
}

export interface RefeicaoPlanejada {
  refeicao: string;
  metas: MetasRefeicao;
  avaliacao: Record<string, unknown>;
  sem_opcoes_seguras: boolean;
  motivo?: string;
  opcoes: OpcaoRefeicao[];
  posicao_escolhida: number | null;
}

export interface PlanejamentoDiario {
  id: string;
  data: string;
  versao: number;
  perfil_versao: number;
  precisa_revalidacao: boolean;
  regiao: RegiaoBrasil;
  energia_dia_kcal: number;
  metodo_energia: MetodoEnergia;
  avisos: string[];
  avisos_metas: string[];
  refeicoes: Partial<Record<RefeicaoChave, RefeicaoPlanejada>>;
  atualizado_em: string | null;
}

export interface SemanaPlanejada {
  inicio: string;
  fim: string;
  dias: PlanejamentoDiario[];
}

export interface SubstitutoAlimento {
  codigo: string;
  nome: string;
  motivo: string;
  distancia_no_mapa: number;
  por_100g: Record<string, number | string | null>;
  comum: boolean;
  gramas: number;
  bem_estar_depois: number;
}

export interface ResultadoSubstitutos {
  original: {
    grupo: GrupoAlimento;
    codigo: string;
    alimento: string;
    gramas: number;
    porcao_tipica_g: number;
    subtipo: string;
    novidade?: boolean;
  };
  gaveta_no_mapa: unknown;
  substitutos: SubstitutoAlimento[];
  barrados_pela_trava: number;
}

export interface SalvarPerfilInput {
  cadastro: CadastroForm;
  nao_misturar: [TipoNaoMisturar, TipoNaoMisturar][];
  metodo: MetodoEnergia;
  versao?: number;
}

export interface GerarDiasInput {
  data_inicio: string;
  quantidade_dias: number;
  politica: PoliticaPlanejador;
}

export interface EscolherOpcaoInput {
  data: string;
  versao: number;
  refeicao: RefeicaoChave;
  posicao: number;
}

export interface BuscarSubstitutosInput {
  data: string;
  refeicao: RefeicaoChave;
  posicao: number;
  grupo: GrupoAlimento;
  n?: number;
}

export interface TrocarAlimentoInput {
  data: string;
  versao: number;
  refeicao: RefeicaoChave;
  posicao: number;
  grupo: GrupoAlimento;
  codigo_novo: string;
}

export interface PlanningWorkspaceData {
  perfilEnvelope: PerfilEnvelope;
  semana: SemanaPlanejada;
}
