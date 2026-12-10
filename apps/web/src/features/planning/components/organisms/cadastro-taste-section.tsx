"use client";

import { Utensils } from "lucide-react";

import { FormField } from "@/features/planning/components/molecules/form-field";
import { FormSection } from "@/features/planning/components/molecules/form-section";
import { TagGroup } from "@/features/planning/components/molecules/tag-group";
import { ESTILOS } from "@/features/planning/model/catalog";
import type { CadastroForm } from "@/features/planning/model/planning.types";

interface CadastroTasteSectionProps {
  form: CadastroForm;
  busy: boolean;
  onChangeForm: (next: CadastroForm) => void;
}

export function CadastroTasteSection({ form, busy, onChangeForm }: CadastroTasteSectionProps) {
  return (
    <FormSection
      id="cadastro-gostos"
      icon={Utensils}
      title="Preferências"
      description="Seu jeito de comer. Aqui é gosto, não restrição: ajuda a acertar o cardápio."
    >
      <TagGroup
        title="Estilo alimentar"
        options={ESTILOS}
        selected={[form.estilo_alimentar]}
        mode="single"
        idPrefix="estilo"
        disabled={busy}
        onChange={([next]) => {
          if (next) onChangeForm({ ...form, estilo_alimentar: next });
        }}
      />

      <FormField id="cadastro-nao-gosta" label="O que você não gosta? (separe por vírgula)">
        <textarea
          id="cadastro-nao-gosta"
          maxLength={300}
          rows={3}
          disabled={busy}
          placeholder="jiló, fígado, quiabo"
          value={form.nao_gosta}
          onChange={(event) => onChangeForm({ ...form, nao_gosta: event.target.value })}
          className="bg-card placeholder:text-muted-foreground focus-visible:ring-ring disabled:bg-disabled disabled:text-disabled-foreground min-h-24 w-full resize-y rounded-xl border border-[var(--border-control)] px-3 py-2.5 text-base outline-none focus-visible:ring-2 focus-visible:ring-offset-2 disabled:cursor-not-allowed"
        />
      </FormField>
    </FormSection>
  );
}
