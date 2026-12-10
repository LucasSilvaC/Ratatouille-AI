"use client";

import { useState } from "react";

import { DayArc } from "@/features/planning/components/atoms/day-arc";
import { MealOption } from "@/features/planning/components/molecules/meal-option";
import {
  classificarRefeicoes,
  REFEICOES_CADASTRO,
  REFEICOES_COMPLETAS_IDS,
  REFEICOES_PRINCIPAIS_IDS,
  type PlanoRefeicoes,
} from "@/features/planning/model/catalog";
import { cn } from "@/lib/utils";

interface MealDayPickerProps {
  selected: readonly string[];
  onChange: (next: string[]) => void;
  disabled?: boolean;
}

const PRESETS = [
  { plano: "principais", label: "3 refeições", ids: REFEICOES_PRINCIPAIS_IDS },
  { plano: "completas", label: "5 refeições", ids: REFEICOES_COMPLETAS_IDS },
] as const;

const SUMMARY: Record<PlanoRefeicoes, string> = {
  principais: "3 refeições: café da manhã, almoço e jantar.",
  completas: "5 refeições: o dia completo, com os dois lanches.",
  incompleto: "Escolha as 3 refeições principais ou as 5 do dia completo.",
};

/** The day's meals laid on a sky arc: the sun follows the meal in focus and sets at dinner. */
export function MealDayPicker({ selected, onChange, disabled = false }: MealDayPickerProps) {
  const [spotlight, setSpotlight] = useState<number | null>(null);
  const plano = classificarRefeicoes(selected);
  const lastServed = REFEICOES_CADASTRO.reduce(
    (last, meal, index) => (selected.includes(meal.id) ? index : last),
    0,
  );
  const sunIndex = spotlight ?? lastServed;

  function toggle(id: string) {
    onChange(selected.includes(id) ? selected.filter((item) => item !== id) : [...selected, id]);
  }

  return (
    <fieldset disabled={disabled} className="min-w-0 space-y-4">
      <legend className="text-base font-semibold">Refeições do dia</legend>
      <div className="-mt-1 flex flex-wrap items-center justify-between gap-3">
        <p className="text-muted-foreground max-w-md text-sm">
          Toque nos pratos que você costuma comer ou use um atalho.
        </p>
        <div className="bg-muted inline-flex rounded-full p-1">
          {PRESETS.map((preset) => (
            <button
              key={preset.plano}
              type="button"
              aria-pressed={plano === preset.plano}
              onClick={() => onChange([...preset.ids])}
              className="aria-pressed:bg-card aria-pressed:text-foreground text-muted-foreground min-h-9 rounded-full px-3.5 text-sm font-semibold transition-[background-color,color,box-shadow] duration-[var(--duration-fast)] aria-pressed:shadow-[var(--shadow-card)]"
            >
              {preset.label}
            </button>
          ))}
        </div>
      </div>

      <div className="relative">
        <DayArc
          progress={(sunIndex + 0.5) / REFEICOES_CADASTRO.length}
          night={REFEICOES_CADASTRO[sunIndex]?.id === "jantar"}
        />
        <div className="-mt-3 grid grid-cols-5 gap-1 sm:gap-3">
          {REFEICOES_CADASTRO.map((meal, index) => (
            <MealOption
              key={meal.id}
              meal={meal.id}
              label={meal.label}
              checked={selected.includes(meal.id)}
              onToggle={() => toggle(meal.id)}
              onSpotlight={() => setSpotlight(index)}
              onSpotlightEnd={() => setSpotlight(null)}
            />
          ))}
        </div>
      </div>

      <p
        aria-live="polite"
        className={cn(
          "flex items-center gap-2 text-sm font-medium",
          plano === "incompleto" ? "text-warning" : "text-herb",
        )}
      >
        <span
          className={cn(
            "size-2 shrink-0 rounded-full",
            plano === "incompleto" ? "bg-warning" : "bg-herb",
          )}
          aria-hidden="true"
        />
        {SUMMARY[plano]}
      </p>
    </fieldset>
  );
}
