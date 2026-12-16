"use client";

import { MealFilterChips } from "@/features/planning/components/molecules/meal-filter-chips";
import { WeekMealCell } from "@/features/planning/components/molecules/week-meal-cell";
import { HomeMobileWeek } from "@/features/planning/components/organisms/home-mobile-week";
import type { HomeCalendarViewModel } from "@/features/planning/view-models/use-home-calendar";
import { cn } from "@/lib/utils";

export function HomeWeekBoard({ vm }: { vm: HomeCalendarViewModel }) {
  const focused = vm.mealFilter !== "todas";
  return (
    <>
      <div className="border-b px-4 py-3">
        <MealFilterChips meals={vm.meals} value={vm.mealFilter} onChange={vm.setMealFilter} />
      </div>
      <HomeMobileWeek vm={vm} />
      <div
        className="hidden overflow-x-auto md:block"
        role="region"
        aria-label="Planejamento semanal"
        tabIndex={0}
      >
        <table className="w-full min-w-[860px] table-fixed border-collapse text-sm">
          <caption className="sr-only">
            Refeições de {vm.weekLabel}. Selecione uma refeição para ver os detalhes do dia.
          </caption>
          <thead>
            <tr className="border-b">
              <th
                scope="col"
                className="text-muted-foreground w-24 p-3 text-left text-xs font-medium"
              >
                Refeições
              </th>
              {vm.columns.map((day) => (
                <th
                  scope="col"
                  key={day.iso}
                  className={cn("border-l p-2 font-normal", day.selected && "bg-primary-soft")}
                >
                  <button
                    type="button"
                    disabled={vm.busy}
                    aria-pressed={day.selected}
                    aria-label={`Ver ${day.fullLabel}`}
                    onClick={() => void vm.selectDate(day.iso)}
                    className="hover:bg-muted flex min-h-16 w-full flex-col items-center justify-center gap-1 rounded-lg disabled:opacity-50"
                  >
                    <span className="text-muted-foreground text-xs capitalize">{day.label}</span>
                    <span
                      className={cn(
                        "flex size-8 items-center justify-center rounded-full text-lg font-semibold tabular-nums",
                        day.today && "bg-primary text-primary-foreground",
                      )}
                    >
                      {day.number}
                    </span>
                    {day.today && <span className="text-primary text-xs font-semibold">Hoje</span>}
                  </button>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {vm.visibleMeals.map((meal) => (
              <tr key={meal.key} className="border-b last:border-b-0">
                <th scope="row" className="p-3 text-left align-top text-xs font-medium">
                  <span className="text-xl" aria-hidden="true">
                    {meal.emoji}
                  </span>
                  <span className="mt-1 block font-semibold">{meal.label}</span>
                  <span className="text-muted-foreground block" aria-hidden="true">
                    {meal.hour}
                  </span>
                </th>
                {vm.columns.map((day) => {
                  const item = day.meals.find((entry) => entry.key === meal.key)!;
                  return (
                    <td
                      key={day.iso}
                      className={cn(
                        "border-l p-1.5 align-top",
                        day.selected && "bg-primary-soft/40",
                      )}
                    >
                      <WeekMealCell
                        item={item}
                        dayLabel={day.fullLabel}
                        focused={focused}
                        disabled={vm.busy}
                        onOpen={() => void vm.openMeal(day.iso, meal.key)}
                      />
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
