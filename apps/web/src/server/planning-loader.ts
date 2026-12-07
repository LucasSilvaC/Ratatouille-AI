import "server-only";

import {
  PlanningApiError,
  planningService,
  type PlanningWorkspaceData,
} from "@/server/planning-composition";
import { readSession } from "@/server/presentation/auth/session-cookies";

export type InitialPlanningLoadResult =
  { ok: true; data: PlanningWorkspaceData } | { ok: false; message: string };

export async function loadInitialPlanningWorkspace(
  referenceDateIso?: string,
): Promise<InitialPlanningLoadResult> {
  const { access } = await readSession();
  if (!access) {
    return { ok: false, message: "Sua sessão expirou. Entre novamente." };
  }
  try {
    return {
      ok: true,
      data: await planningService.loadWorkspace(access, referenceDateIso),
    };
  } catch (error) {
    if (error instanceof PlanningApiError && error.status === 401) {
      return { ok: false, message: "Sua sessão expirou. Entre novamente." };
    }
    return {
      ok: false,
      message: "Não foi possível carregar seu planejamento na API. Tente novamente.",
    };
  }
}
