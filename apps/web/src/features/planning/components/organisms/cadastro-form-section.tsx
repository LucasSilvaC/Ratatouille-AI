"use client";

import { CadastroActionBar } from "@/features/planning/components/molecules/cadastro-action-bar";
import { CadastroAboutSection } from "@/features/planning/components/organisms/cadastro-about-section";
import { CadastroBodySection } from "@/features/planning/components/organisms/cadastro-body-section";
import { CadastroRestrictionsSection } from "@/features/planning/components/organisms/cadastro-restrictions-section";
import { CadastroRoutineSection } from "@/features/planning/components/organisms/cadastro-routine-section";
import { CadastroTasteSection } from "@/features/planning/components/organisms/cadastro-taste-section";
import type {
  AvaliacaoGuardiao,
  CadastroForm,
  EntradaPlanejador,
  TipoNaoMisturar,
} from "@/features/planning/model/planning.types";

interface CadastroFormSectionProps {
  form: CadastroForm;
  naoMisturar: [TipoNaoMisturar, TipoNaoMisturar][];
  preview: AvaliacaoGuardiao & { entrada: EntradaPlanejador | null };
  busyAction: string | null;
  generationBlocked?: boolean;
  onChangeForm: (next: CadastroForm) => void;
  onChangeNaoMisturar: (next: [TipoNaoMisturar, TipoNaoMisturar][]) => void;
  onSaveProfile: () => void;
  onSaveAndGenerate: () => void;
}

export function CadastroFormSection({
  form,
  naoMisturar,
  preview,
  busyAction,
  generationBlocked,
  onChangeForm,
  onChangeNaoMisturar,
  onSaveProfile,
  onSaveAndGenerate,
}: CadastroFormSectionProps) {
  const busy = busyAction !== null;

  return (
    <form
      className="space-y-5"
      aria-busy={busy}
      onSubmit={(event) => {
        event.preventDefault();
        onSaveAndGenerate();
      }}
    >
      <CadastroAboutSection form={form} busy={busy} onChangeForm={onChangeForm} />
      <CadastroBodySection form={form} busy={busy} onChangeForm={onChangeForm} />
      <CadastroRoutineSection form={form} busy={busy} onChangeForm={onChangeForm} />
      <CadastroRestrictionsSection
        form={form}
        naoMisturar={naoMisturar}
        busy={busy}
        onChangeForm={onChangeForm}
        onChangeNaoMisturar={onChangeNaoMisturar}
      />
      <CadastroTasteSection form={form} busy={busy} onChangeForm={onChangeForm} />
      <CadastroActionBar
        status={preview.status}
        reasons={preview.pendencias}
        busyAction={busyAction}
        generationBlocked={generationBlocked}
        onSaveProfile={onSaveProfile}
      />
    </form>
  );
}
