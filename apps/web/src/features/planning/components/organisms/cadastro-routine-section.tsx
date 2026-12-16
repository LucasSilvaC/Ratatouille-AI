"use client";

import { Activity } from "lucide-react";

import { FormSection } from "@/features/planning/components/molecules/form-section";
import { MealDayPicker } from "@/features/planning/components/molecules/meal-day-picker";
import { PalSlider } from "@/features/planning/components/molecules/pal-slider";
import type { CadastroForm } from "@/features/planning/model/planning.types";

interface CadastroRoutineSectionProps {
  form: CadastroForm;
  busy: boolean;
  onChangeForm: (next: CadastroForm) => void;
}

export function CadastroRoutineSection({ form, busy, onChangeForm }: CadastroRoutineSectionProps) {
  return (
    <FormSection
      id="cadastro-rotina"
      icon={Activity}
      title="Rotina e energia"
      description="Quanto você se movimenta e quantas refeições faz por dia."
    >
      <PalSlider
        value={form.pal}
        disabled={busy}
        onChange={(pal) => onChangeForm({ ...form, pal })}
      />

      <MealDayPicker
        selected={form.refeicoes}
        disabled={busy}
        onChange={(refeicoes) => onChangeForm({ ...form, refeicoes })}
      />
    </FormSection>
  );
}
