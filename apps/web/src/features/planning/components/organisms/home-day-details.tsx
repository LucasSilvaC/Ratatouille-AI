import Link from "next/link";

import type { HomeCalendarViewModel } from "@/features/planning/view-models/use-home-calendar";

export function HomeDayDetails({ vm }: { vm: HomeCalendarViewModel }) {
  if (!vm.selectedDay) return null;
  return (
    <section
      aria-labelledby="selected-day-heading"
      className="bg-card rounded-xl border p-5 md:p-6"
    >
      <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
        <h2 id="selected-day-heading" className="text-xl capitalize">
          {vm.dayLabel}
        </h2>
        <Link
          href="/formulario"
          className="text-primary text-sm font-semibold underline underline-offset-4"
        >
          Editar no planejador
        </Link>
      </div>
      {vm.selectedDay.precisa_revalidacao ? (
        <p role="status">
          Seu perfil alimentar mudou. Revise o planejamento no formulário antes de usar estas
          refeições.
        </p>
      ) : (
        <dl className="grid gap-x-6 gap-y-5 sm:grid-cols-2 xl:grid-cols-4">
          {vm.details.map((item) => (
            <div key={item.key}>
              <dt className="mb-2 font-semibold">{item.label}</dt>
              <dd className="text-muted-foreground text-sm">
                {item.option ? (
                  <>
                    <ul className="space-y-2">
                      {item.option.itens.map((food, index) => (
                        <li key={`${food.codigo}-${index}`} className="flex justify-between gap-2">
                          <span>{food.alimento}</span>
                          <span className="shrink-0 tabular-nums">{Math.round(food.gramas)} g</span>
                        </li>
                      ))}
                    </ul>
                    <p className="mt-3 text-xs tabular-nums">
                      {Math.round(item.option.totais.energia_kcal)} kcal ·{" "}
                      {item.chosen ? "Opção escolhida" : "Primeira sugestão"}
                    </p>
                  </>
                ) : (
                  <p>
                    {item.unavailable
                      ? item.meal?.motivo || "Nenhuma opção segura encontrada para suas restrições."
                      : "Nenhuma refeição planejada."}
                  </p>
                )}
              </dd>
            </div>
          ))}
        </dl>
      )}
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
