"use client";

import { useRouter } from "next/navigation";

import {
  usePlanningWorkspace,
  type InitialWorkspaceInput,
} from "@/features/planning/view-models/use-planning-workspace";

/** Profile form page: edits the cadastro and sends the user to the weekly calendar on the home. */
export function useProfileForm(initialData: InitialWorkspaceInput) {
  const router = useRouter();
  const workspace = usePlanningWorkspace(initialData);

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
    busyAction: workspace.busyAction,
    error: workspace.error,
    notice: workspace.notice,
    retry: () => void workspace.refreshWeek(),
    saveProfile: () => void workspace.saveProfile(),
    saveAndGenerate: () => void saveAndGenerate(),
  };
}
