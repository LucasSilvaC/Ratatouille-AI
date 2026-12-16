"use client";

import Link from "next/link";
import type { CSSProperties } from "react";

import { Button } from "@/components/atoms/button";
import { DayMealCard } from "@/features/planning/components/molecules/day-meal-card";
import type { HomeCalendarViewModel } from "@/features/planning/view-models/use-home-calendar";

/** Main view of the selected day: what is on the plate, meal by meal. */
export function HomeDayOverview({ vm }: { vm: HomeCalendarViewModel }) {
  if (!vm.selectedDay) return null;
  const { planned, target, percent } = vm.dayEnergy;

  return (
    <section
      id="home-day-overview"
      aria-labelledby="selected-day-heading"
      className="bg-card min-w-0 scroll-mt-4 rounded-2xl border p-4 shadow-sm sm:p-5 md:p-6"
    >
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-muted-foreground text-sm capitalize">{vm.dayLabel}</p>
          <h2 id="selected-day-heading" className="text-2xl">
            {vm.isToday ? "Hoje no seu prato" : "No seu prato neste dia"}
          </h2>
        </div>
        <Link
          href="/formulario"
          className="text-primary text-sm font-semibold underline underline-offset-4"
        >
          Editar perfil alimentar
        </Link>
      </div>

      {vm.selectedDay.precisa_revalidacao && (
        <div className="bg-muted mt-5 space-y-3 rounded-xl p-4" role="status">
          <p>
            Este dia está desatualizado após mudanças no perfil, nas preferências ou nas regras
            alimentares. Revise e salve seu perfil alimentar antes de regenerar este dia.
          </p>
          <Button
            className="w-full sm:w-auto"
            disabled={vm.busy || !vm.canGenerate}
            onClick={vm.requestRegeneration}
          >
            Regenerar este dia com minhas preferências
          </Button>
        </div>
      )}

      {target > 0 && (
        <div className="mt-5 space-y-2">
          <p className="flex flex-wrap items-baseline justify-between gap-2 text-sm">
            <span className="font-semibold tabular-nums">
              {planned.toLocaleString("pt-BR")} kcal planejadas
            </span>
            <span className="text-muted-foreground tabular-nums">
              meta do dia: {target.toLocaleString("pt-BR")} kcal
            </span>
          </p>
          <div
            role="meter"
            aria-label="Energia planejada em relação à meta do dia"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={percent}
            aria-valuetext={`${percent}% da meta`}
            className="bg-muted h-2.5 overflow-hidden rounded-full"
          >
            <div
              className="from-herb to-primary h-full origin-left rounded-full bg-gradient-to-r transition-transform duration-500 ease-[var(--ease-out)] motion-reduce:transition-none"
              style={{ transform: `scaleX(${percent / 100})` } as CSSProperties}
            />
          </div>
        </div>
      )}

      <div className="mt-6 grid items-start gap-3 md:grid-cols-2 xl:grid-cols-3">
        {vm.details.map((item) => (
          <DayMealCard
            key={item.key}
            item={item}
            expanded={vm.expandedMeal === item.key}
            onToggle={() => vm.toggleMeal(item.key)}
            swapDisabled={vm.busy || !vm.canGenerate || item.stale || item.unavailable}
            onSwap={(group, label) => {
              if (vm.selectedDay)
                void vm.substitution.open(
                  vm.selectedDay,
                  item.key,
                  item.meal?.posicao_escolhida ?? 0,
                  group,
                  label,
                );
            }}
          />
        ))}
      </div>

      {vm.warnings.length > 0 && (
        <ul
          aria-label="Avisos do planejamento"
          className="text-muted-foreground mt-5 space-y-2 border-t pt-4 text-sm"
        >
          {vm.warnings.map((warning) => (
            <li key={warning}>{warning}</li>
          ))}
        </ul>
      )}
    </section>
  );
}
