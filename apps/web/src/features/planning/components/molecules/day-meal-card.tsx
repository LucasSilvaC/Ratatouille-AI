"use client";

import { CheckCircle2, ChevronDown } from "lucide-react";

import { FoodEmojiStack } from "@/features/planning/components/atoms/food-emoji-stack";
import type { HomeCalendarViewModel } from "@/features/planning/view-models/use-home-calendar";
import { cn } from "@/lib/utils";

import "./day-meal-card.css";

type DayMeal = HomeCalendarViewModel["details"][number];

interface DayMealCardProps {
  item: DayMeal;
  expanded: boolean;
  onToggle: () => void;
}

function emptyMessage(item: DayMeal): string {
  if (item.stale) return "Seu perfil mudou. Revise o planejamento antes de usar esta refeição.";
  if (item.unavailable)
    return item.meal?.motivo || "Nenhuma opção segura encontrada para suas restrições.";
  return "Nenhuma refeição planejada.";
}

/** A meal of the day: food emojis at a glance, foods, portions and nutrients when expanded. */
export function DayMealCard({ item, expanded, onToggle }: DayMealCardProps) {
  const panelId = `day-meal-${item.key}`;
  const totals = item.option?.totais;

  return (
    <article
      className={cn(
        "bg-card rounded-2xl border transition-shadow duration-[var(--duration-medium)]",
        expanded && "shadow-[var(--shadow-panel)]",
      )}
    >
      <h3 className="text-base">
        <button
          type="button"
          aria-expanded={expanded}
          aria-controls={panelId}
          onClick={onToggle}
          className="group hover:bg-muted/50 flex w-full flex-col gap-3 rounded-2xl p-4 text-left transition-colors"
        >
          <span className="flex w-full items-center gap-3">
            <span
              className={cn(
                "grid size-11 shrink-0 place-items-center rounded-xl text-2xl",
                item.tint,
              )}
              aria-hidden="true"
            >
              {item.emoji}
            </span>
            <span className="min-w-0 flex-1">
              <span className="block font-semibold">{item.label}</span>
              <span className="text-muted-foreground block text-xs">
                <span aria-hidden="true">{item.hour} · </span>
                {item.kcal !== null ? `${item.kcal} kcal` : "Sem opção"}
              </span>
            </span>
            <ChevronDown
              size={20}
              aria-hidden="true"
              className="text-muted-foreground shrink-0 transition-transform duration-[var(--duration-medium)] group-aria-expanded:rotate-180 motion-reduce:transition-none"
            />
          </span>
          {item.foods.length > 0 ? (
            <span className="flex w-full items-center gap-3">
              <FoodEmojiStack emojis={item.foods.map((food) => food.emoji)} size="lg" />
              <span className="line-clamp-2 min-w-0 text-sm font-medium">{item.shortTitle}</span>
            </span>
          ) : (
            <span className="text-muted-foreground text-sm">{emptyMessage(item)}</span>
          )}
        </button>
      </h3>

      {expanded && totals && (
        <div id={panelId} className="day-meal-card__panel space-y-4 border-t px-4 pt-4 pb-5">
          <ul className="space-y-2">
            {item.foods.map((food) => (
              <li key={food.id} className="flex items-center gap-3">
                <span
                  className="bg-muted grid size-9 shrink-0 place-items-center rounded-full text-lg"
                  aria-hidden="true"
                >
                  {food.emoji}
                </span>
                <span className="min-w-0 flex-1">
                  <span className="block text-sm font-semibold">{food.shortName}</span>
                  <span className="text-muted-foreground block truncate text-xs">
                    {food.fullName}
                  </span>
                </span>
                <span className="shrink-0 text-sm font-semibold tabular-nums">{food.grams} g</span>
              </li>
            ))}
          </ul>
          <dl className="grid grid-cols-2 gap-2 text-xs sm:grid-cols-4">
            {[
              ["Proteína", `${totals.proteina_g.toFixed(1)} g`],
              ["Carboidrato", `${totals.carboidrato_g.toFixed(1)} g`],
              ["Gordura", `${totals.gordura_g.toFixed(1)} g`],
              ["Fibra", `${totals.fibra_g.toFixed(1)} g`],
            ].map(([label, value]) => (
              <div key={label} className="bg-muted/60 rounded-lg px-2.5 py-2">
                <dt className="text-muted-foreground">{label}</dt>
                <dd className="font-semibold tabular-nums">{value}</dd>
              </div>
            ))}
          </dl>
          <p className="text-muted-foreground flex items-center gap-1.5 text-xs">
            {item.chosen && <CheckCircle2 className="text-herb size-3.5" aria-hidden="true" />}
            {item.chosen ? "Opção escolhida por você" : "Primeira sugestão do planejador"}
          </p>
        </div>
      )}
      {expanded && !totals && (
        <p id={panelId} className="text-muted-foreground border-t px-4 py-4 text-sm">
          {emptyMessage(item)}
        </p>
      )}
    </article>
  );
}
