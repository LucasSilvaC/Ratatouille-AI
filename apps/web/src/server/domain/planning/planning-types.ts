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

export type StatusAtendimentoGuardiao = "PERMITIDO" | "COM_CUIDADOS" | "PENDENTE" | "NAO_PERMITIDO";
export type CategoriaGuardiao =
  "alergia" | "intolerância" | "condição de saúde" | "estilo alimentar";
export interface ReferenciaFonte {
  documento: string;
  pagina: number | null;
  trecho: string | null;
}
export interface ProvenienciaRestricao {
  tipo: "declaracao_usuario" | "regra_deterministica" | "derivado_verificado" | "politica_produto";
  referencia: string;
  versao: string | null;
}
export interface RestricaoGuardiao {
  identificador: string;
  proveniencia: ProvenienciaRestricao;
}
export interface IngredienteExcluidoGuardiao extends RestricaoGuardiao {
  relacao: "declarado_diretamente" | "derivado_verificado";
}
export interface RegraOperacionalGuardiao {
  categoria: CategoriaGuardiao;
  declaracao: string;
  restricoes_planejador: string[];
  fontes: ReferenciaFonte[];
}
export interface SugestaoPoliticaGuardiao {
  estado: "PENDENTE_AVALIACAO";
  politica_sugerida: "ATENDE" | "NAO_ATENDE" | "INCONCLUSIVO";
  fundamentacao: "EXPLICITA" | "INFERIDA" | "INCONCLUSIVA";
  justificativa: string;
  regras_sugeridas: {
    descricao: string;
    fontes: ReferenciaFonte[];
    restricoes_planejador: string[];
  }[];
  fontes: ReferenciaFonte[];
  modelo: string;
}
export interface ResultadoGuardiao {
  status_atendimento: StatusAtendimentoGuardiao;
  justificativa: { resumo: string; fontes: ReferenciaFonte[] };
  restricoes: RestricaoGuardiao[];
  ingredientes_excluidos: IngredienteExcluidoGuardiao[];
  regras_operacionais: RegraOperacionalGuardiao[];
  respostas_nutripedia: {
    categoria: CategoriaGuardiao;
    declaracao: string;
    texto: string;
    modelo: string;
    recusou: boolean;
    citou_fonte: boolean;
    fontes: ReferenciaFonte[];
    sugestao_politica: SugestaoPoliticaGuardiao | null;
    estado_extracao_sugestao: "NAO_SOLICITADA" | "CONCLUIDA" | "INDISPONIVEL";
  }[];
  orientacoes_seguranca: { texto: string; fontes: ReferenciaFonte[] }[];
  alertas: { descricao: string; fontes: ReferenciaFonte[] }[];
  pendencias: {
    tipo: "ESCLARECIMENTO_USUARIO" | "ANALISE_SEGURANCA" | "CONSULTA_RAG" | "AVALIACAO_EXTERNA";
    estado: "ABERTA" | "RESOLVIDA";
    descricao: string;
    campo: string | null;
    pergunta: string | null;
    rodada: number | null;
    resposta: string | null;
  }[];
}

export interface AvaliacaoGuardiao {
  status_guardiao?: StatusAtendimentoGuardiao;
  guardiao?: ResultadoGuardiao;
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
  ingredientes_excluidos?: {
    identificador: string;
    motivo?: string;
    fonte?: string;
    relacao?: string;
    proveniencia?: ProvenienciaRestricao;
  }[];
  criterios_excluidos?: { criterio: CriterioExcluido; motivo?: string; fonte?: string }[];
  faixas_macro?: FaixaMacro[];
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

export type CriterioExcluido = "frituras" | "ultraprocessados" | "embutidos";
export interface FaixaMacro {
  carboidrato_pct?: [number, number];
  gordura_pct?: [number, number];
  revisado_por: string;
  motivo?: string;
  fonte?: string;
}
export interface PreferenciasPlanejador {
  evitar: { termo: string; origem: "conversa" | "guardiao"; motivo: string; fonte?: string }[];
  ver_menos: { termo: string; nivel: number }[];
  criterios_excluidos: { criterio: CriterioExcluido; motivo: string; fonte?: string }[];
}
export interface MetasMacro {
  origem: "guardiao" | "padrao";
  faixas_pct: {
    carboidrato: [number, number];
    gordura: [number, number];
    proteina: [number, number];
  };
  metas_pct: { carboidrato: number; proteina: number; gordura: number };
  fichas: { revisado_por?: string; motivo?: string; fonte?: string }[];
}
export interface SessaoPlanejador {
  sessao_id: string;
  versao: number;
  data: string;
  refeicoes: RefeicaoChave[];
  energia_dia_kcal: number;
  metodo_energia: MetodoEnergia;
  avisos: string[];
  avisos_metas: string[];
}
export interface PlanningPreferencesData {
  sessao: SessaoPlanejador;
  preferencias: PreferenciasPlanejador;
  metas: MetasMacro;
}
export interface ApplyPlanningPreferenceInput {
  sessaoId: string;
  versao: number;
  ferramenta: "evitar_alimento" | "preferir_menos";
  termo: string;
}
export interface PlanningPreferenceMutation {
  sessao_id: string;
  versao: number;
  preferencias: PreferenciasPlanejador;
  pedido: {
    termo: string;
    origem?: "conversa" | "guardiao";
    motivo?: string;
    fonte?: string;
    nivel?: number;
    ja_evitado?: boolean;
  };
}
export interface ExecucaoPlanejador<T> {
  sessao_id: string;
  versao: number;
  resultado: {
    versao: "1";
    ok: true;
    ferramenta: string;
    dados: T;
    avisos: string[];
    avisos_metas: string[];
    erro: null;
  };
}
