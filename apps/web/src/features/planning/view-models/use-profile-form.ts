"use client";

import { useRouter } from "next/navigation";

import { usePlanningRuntime } from "./planning-runtime";

import { canPlanProfile } from "@/features/planning/model/can-plan-profile";
import { prepareGuardianAnalysis } from "@/features/planning/model/guardian-analysis";
import {
  usePlanningWorkspace,
  type InitialWorkspaceInput,
} from "@/features/planning/view-models/use-planning-workspace";

/** Profile form page: edits the cadastro and sends the user to the weekly calendar on the home. */
export function useProfileForm(initialData: InitialWorkspaceInput) {
  const router = useRouter();
  const runtime = usePlanningRuntime();
  const workspace = usePlanningWorkspace(initialData);
  const saved = workspace.profile;
  const savedAnalysis = saved ? prepareGuardianAnalysis(saved.avaliacao, saved.entrada) : null;
  const isAnalysisStale =
    saved !== null &&
    (JSON.stringify(workspace.form) !== JSON.stringify(saved.cadastro) ||
      JSON.stringify(workspace.naoMisturar) !== JSON.stringify(saved.nao_misturar));
  const generationBlocked = saved !== null && !isAnalysisStale && !canPlanProfile(saved);

  async function saveAndGenerate() {
    const generated = await workspace.saveProfileAndGenerateWeek();
    if (generated) router.push(`${runtime.basePath}/#semana`);
  }

  return {
    description: runtime.isDemo
      ? "Explore o formulário com o perfil de exemplo. Os cardápios prontos usam os dados originais; alterações ficam neste navegador e não passam por uma nova análise do Guardião."
      : "Conte como é seu corpo, sua rotina e o que você não pode ou não quer comer. O Guardião confere cada resposta antes de montarmos sua semana.",
    form: workspace.form,
    setForm: workspace.setForm,
    naoMisturar: workspace.naoMisturar,
    setNaoMisturar: workspace.setNaoMisturar,
    guardianPreview: workspace.guardianPreview,
    savedAnalysis,
    isAnalysisStale,
    generationBlocked,
    busyAction: workspace.busyAction,
    error: workspace.error,
    notice: workspace.notice,
    retry: () => void workspace.refreshWeek(),
    saveProfile: () => void workspace.saveProfile(),
    saveAndGenerate: () => void saveAndGenerate(),
  };
}
