import type {
  ApplyPlanningPreferenceInput,
  ExecucaoPlanejador,
  MetasMacro,
  PlanningPreferenceMutation,
  PreferenciasPlanejador,
  SessaoPlanejador,
  BuscarSubstitutosInput,
  EscolherOpcaoInput,
  GerarDiasInput,
  PerfilEnvelope,
  PlanejamentoDiario,
  ResultadoSubstitutos,
  SalvarPerfilInput,
  TrocarAlimentoInput,
} from "@/server/domain/planning/planning-types";

export interface PlanningGateway {
  getSession(token: string, sessaoId: string): Promise<SessaoPlanejador>;
  getPreferences(
    token: string,
    sessaoId: string,
    versao: number,
  ): Promise<ExecucaoPlanejador<PreferenciasPlanejador>>;
  getMacroTargets(
    token: string,
    sessaoId: string,
    versao: number,
  ): Promise<ExecucaoPlanejador<MetasMacro>>;
  applyPreference(
    token: string,
    input: ApplyPlanningPreferenceInput,
  ): Promise<PlanningPreferenceMutation>;
  getProfile(token: string): Promise<PerfilEnvelope>;
  saveProfile(token: string, input: SalvarPerfilInput): Promise<PerfilEnvelope>;
  listDays(token: string, inicio: string, fim: string): Promise<PlanejamentoDiario[]>;
  generateDays(token: string, input: GerarDiasInput): Promise<PlanejamentoDiario[]>;
  chooseOption(token: string, input: EscolherOpcaoInput): Promise<PlanejamentoDiario>;
  getSubstitutes(token: string, input: BuscarSubstitutosInput): Promise<ResultadoSubstitutos>;
  swapIngredient(token: string, input: TrocarAlimentoInput): Promise<PlanejamentoDiario>;
  deleteDay(token: string, data: string, versao: number): Promise<void>;
}
