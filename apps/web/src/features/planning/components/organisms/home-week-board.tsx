"use client";

import { calendarMeals } from "@/features/planning/model/home-calendar";
import type { HomeCalendarViewModel } from "@/features/planning/view-models/use-home-calendar";
import { cn } from "@/lib/utils";

export function HomeWeekBoard({ vm }: { vm: HomeCalendarViewModel }) {
  return (
    <div className="overflow-x-auto" role="region" aria-label="Planejamento semanal" tabIndex={0}>
      <table className="w-full min-w-[860px] table-fixed border-collapse text-sm">
        <caption className="sr-only">
          Refeições de {vm.weekLabel}. Selecione uma refeição para ver o dia abaixo.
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
          {calendarMeals.map((meal, index) => (
            <tr key={meal.key} className="border-b last:border-b-0">
              <th
                scope="row"
                className="text-muted-foreground p-3 text-left align-top text-xs font-medium"
              >
                {meal.label}
              </th>
              {vm.columns.map((day) => {
                const item = day.meals[index]!;
                return (
                  <td
                    key={day.iso}
                    className={cn("border-l p-1.5 align-top", day.selected && "bg-primary-soft/40")}
                  >
                    <button
                      type="button"
                      disabled={vm.busy}
                      onClick={() => void vm.selectDate(day.iso)}
                      aria-label={`${meal.label}, ${day.fullLabel}: ${item.title}`}
                      className={cn(
                        "hover:ring-primary flex min-h-28 w-full flex-col gap-2 rounded-lg p-3 text-left transition-colors hover:ring-1 disabled:opacity-50",
                        item.meal ? item.tint : "bg-background text-muted-foreground",
                      )}
                    >
                      <span className="line-clamp-3 text-xs leading-relaxed font-medium">
                        {item.meal ? item.title : "Sem planejamento"}
                      </span>
                      {item.option && (
                        <span className="text-muted-foreground mt-auto text-xs tabular-nums">
                          {Math.round(item.option.totais.energia_kcal)} kcal
                        </span>
                      )}
                      {item.option && (
                        <span className="text-muted-foreground text-xs">
                          {item.chosen ? "Escolhida" : "Sugestão"}
                        </span>
                      )}
                    </button>
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
