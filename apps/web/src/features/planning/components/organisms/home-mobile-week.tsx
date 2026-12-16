"use client";

import { WeekMealCell } from "@/features/planning/components/molecules/week-meal-cell";
import type { HomeCalendarViewModel } from "@/features/planning/view-models/use-home-calendar";
import { cn } from "@/lib/utils";

export function HomeMobileWeek({ vm }: { vm: HomeCalendarViewModel }) {
  return (
    <div className="space-y-3 p-3 md:hidden" aria-label="Semana por dia" role="group">
      {vm.columns.map((day) => (
        <details
          key={day.iso}
          open={day.selected}
          className={cn("rounded-xl border", day.selected && "border-primary bg-primary-soft/40")}
        >
          <summary className="min-h-12 cursor-pointer rounded-xl p-3 font-semibold capitalize">
            {day.fullLabel}
            {day.today && <span className="text-primary ml-2 text-xs">Hoje</span>}
          </summary>
          <div className="space-y-3 border-t p-3">
            <button
              type="button"
              disabled={vm.busy}
              aria-pressed={day.selected}
              onClick={() => void vm.selectDate(day.iso)}
              className="text-primary hover:bg-muted min-h-11 w-full rounded-lg border px-3 py-2 text-sm font-semibold disabled:opacity-50"
            >
              Ver detalhes deste dia
            </button>
            {day.meals
              .filter((meal) => vm.mealFilter === "todas" || meal.key === vm.mealFilter)
              .map((meal) => (
                <div key={meal.key} className="min-w-0">
                  <p className="mb-1 flex flex-wrap items-center gap-2 text-sm font-semibold">
                    <span aria-hidden="true">{meal.emoji}</span>
                    {meal.label}
                  </p>
                  <WeekMealCell
                    item={meal}
                    dayLabel={day.fullLabel}
                    focused={false}
                    disabled={vm.busy}
                    onOpen={() => void vm.openMeal(day.iso, meal.key)}
                  />
                </div>
              ))}
          </div>
        </details>
      ))}
    </div>
  );
}
