import type { PlanningGateway } from "@/server/application/ports/planning-gateway";
import { PlanningApiError } from "@/server/domain/planning/planning-errors";
import type {
  ApplyPlanningPreferenceInput,
  PlanningPreferencesData,
  BuscarSubstitutosInput,
  EscolherOpcaoInput,
  GerarDiasInput,
  PlanningWorkspaceData,
  SalvarPerfilInput,
  TrocarAlimentoInput,
} from "@/server/domain/planning/planning-types";

function parseIsoUtc(dateIso: string): Date {
  const [year, month, day] = dateIso.split("-").map(Number);
  return new Date(Date.UTC(year!, month! - 1, day!));
}

function formatIsoUtc(date: Date): string {
  return date.toISOString().slice(0, 10);
}

export function getWeekRange(referenceDateIso?: string): { inicio: string; fim: string } {
  const baseIso =
    referenceDateIso ??
    new Intl.DateTimeFormat("en-CA", { timeZone: "America/Sao_Paulo" }).format(new Date());
  const date = parseIsoUtc(baseIso);
  const dayOfWeek = date.getUTCDay(); // 0=Sun..6=Sat
  const diffToMonday = dayOfWeek === 0 ? -6 : 1 - dayOfWeek;
  const monday = new Date(date.getTime() + diffToMonday * 86_400_000);
  const sunday = new Date(monday.getTime() + 6 * 86_400_000);
  return { inicio: formatIsoUtc(monday), fim: formatIsoUtc(sunday) };
}

export function createPlanningService(gateway: PlanningGateway) {
  async function requireActiveSession(token: string, sessaoId: string) {
    const { perfil } = await gateway.getProfile(token);
    if (perfil?.sessao_ativa_id !== sessaoId) throw new PlanningApiError(409, "inactive_session");
  }

  return {
    async loadPreferences(token: string, sessaoId: string): Promise<PlanningPreferencesData> {
      await requireActiveSession(token, sessaoId);
      const sessao = await gateway.getSession(token, sessaoId);
      const preferencias = await gateway.getPreferences(token, sessaoId, sessao.versao);
      const metas = await gateway.getMacroTargets(token, sessaoId, preferencias.versao);
      return {
        sessao: { ...sessao, versao: metas.versao },
        preferencias: preferencias.resultado.dados,
        metas: metas.resultado.dados,
      };
    },

    async applyPreference(token: string, input: ApplyPlanningPreferenceInput) {
      await requireActiveSession(token, input.sessaoId);
      const result = await gateway.applyPreference(token, input);
      await requireActiveSession(token, input.sessaoId);
      return result;
    },

    async loadWorkspace(token: string, referenceDateIso?: string): Promise<PlanningWorkspaceData> {
      const { inicio, fim } = getWeekRange(referenceDateIso);
      const [perfilEnvelope, dias] = await Promise.all([
        gateway.getProfile(token),
        gateway.listDays(token, inicio, fim),
      ]);
      return {
        perfilEnvelope,
        semana: { inicio, fim, dias },
      };
    },

    saveProfile(token: string, input: SalvarPerfilInput) {
      return gateway.saveProfile(token, input);
    },

    async generateWeek(token: string, input: GerarDiasInput) {
      const { inicio, fim } = getWeekRange(input.data_inicio);
      const dias = await gateway.generateDays(token, input);
      return { inicio, fim, dias };
    },

    chooseOption(token: string, input: EscolherOpcaoInput) {
      return gateway.chooseOption(token, input);
    },

    getSubstitutes(token: string, input: BuscarSubstitutosInput) {
      return gateway.getSubstitutes(token, input);
    },

    swapIngredient(token: string, input: TrocarAlimentoInput) {
      return gateway.swapIngredient(token, input);
    },

    deleteDay(token: string, data: string, versao: number) {
      return gateway.deleteDay(token, data, versao);
    },
  };
}
