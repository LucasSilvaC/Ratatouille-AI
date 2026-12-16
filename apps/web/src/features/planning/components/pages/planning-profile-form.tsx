"use client";

import { Alert } from "@/components/atoms/alert";
import { ErrorState, PageHeader } from "@/components/molecules/planner-feedback";
import { CadastroFormSection } from "@/features/planning/components/organisms/cadastro-form-section";
import { GuardianProfileAnalysis } from "@/features/planning/components/organisms/guardian-profile-analysis";
import type { InitialWorkspaceInput } from "@/features/planning/view-models/use-planning-workspace";
import { useProfileForm } from "@/features/planning/view-models/use-profile-form";

export function PlanningProfileForm({ initialData }: { initialData: InitialWorkspaceInput }) {
  const vm = useProfileForm(initialData);

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <PageHeader
        title="Seu perfil alimentar"
        description="Conte como é seu corpo, sua rotina e o que você não pode ou não quer comer. O Guardião confere cada resposta antes de montarmos sua semana."
      />

      {vm.error && <ErrorState message={vm.error} onRetry={vm.retry} />}
      {vm.notice && <Alert className="border-herb/30 bg-herb-soft text-herb">{vm.notice}</Alert>}
      {vm.savedAnalysis && (
        <GuardianProfileAnalysis analysis={vm.savedAnalysis} stale={vm.isAnalysisStale} />
      )}

      <CadastroFormSection
        form={vm.form}
        naoMisturar={vm.naoMisturar}
        preview={vm.guardianPreview}
        busyAction={vm.busyAction}
        generationBlocked={vm.generationBlocked}
        onChangeForm={vm.setForm}
        onChangeNaoMisturar={vm.setNaoMisturar}
        onSaveProfile={vm.saveProfile}
        onSaveAndGenerate={vm.saveAndGenerate}
      />
    </div>
  );
}
