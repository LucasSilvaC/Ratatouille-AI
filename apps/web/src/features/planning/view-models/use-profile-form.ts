"use client";

import { useRouter } from "next/navigation";

import { canPlanProfile } from "@/features/planning/model/can-plan-profile";
import { prepareGuardianAnalysis } from "@/features/planning/model/guardian-analysis";
import {
  usePlanningWorkspace,
  type InitialWorkspaceInput,
} from "@/features/planning/view-models/use-planning-workspace";

/** Profile form page: edits the cadastro and sends the user to the weekly calendar on the home. */
export function useProfileForm(initialData: InitialWorkspaceInput) {
  const router = useRouter();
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
    if (generated) router.push("/#semana");
  }

  return {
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
