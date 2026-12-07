"use client";

import {
  ArrowRight,
  CalendarDays,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  Plus,
} from "lucide-react";
import Link from "next/link";
import { ptBR } from "react-day-picker/locale";

import { Button } from "@/components/atoms/button";
import { Calendar } from "@/components/atoms/calendar";
import { FoodBackground } from "@/components/atoms/food-background";
import { LoadingIndicator } from "@/components/molecules/loading-indicator";
import { HomeDayDetails } from "@/features/planning/components/organisms/home-day-details";
import { HomeWeekBoard } from "@/features/planning/components/organisms/home-week-board";
import { useHomeCalendar } from "@/features/planning/view-models/use-home-calendar";
import type { InitialWorkspaceInput } from "@/features/planning/view-models/use-planning-workspace";

interface PlanningHomeProps {
  initialData: InitialWorkspaceInput;
  username: string | null;
  today: string;
}

export function PlanningHome({ initialData, username, today }: PlanningHomeProps) {
  const vm = useHomeCalendar(initialData, today);
  return (
    <main className="mx-auto max-w-[1600px] space-y-6 px-4 py-7 md:px-8 md:py-10">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1>{username ? `Olá, ${username}!` : "Olá! Que bom ter você por aqui."}</h1>
          <p className="text-muted-foreground mt-2">
            Sua semana à mesa começa aqui. Veja o que vem por aí.
          </p>
        </div>
        <Link
          href="/formulario"
          className="text-primary inline-flex min-h-11 items-center gap-2 text-sm font-semibold underline-offset-4 hover:underline"
        >
          Meu perfil alimentar <ArrowRight size={16} aria-hidden="true" />
        </Link>
      </div>

      <section
        className="relative isolate overflow-hidden rounded-2xl p-3 md:p-6"
        aria-labelledby="home-calendar-heading"
      >
        <FoodBackground variant="suco" interactive={false} />
        <div className="text-primary-foreground mb-5 flex items-center gap-3 px-2 pt-2">
          <CalendarDays className="size-6" aria-hidden="true" />
          <div>
            <h2 id="home-calendar-heading" className="text-2xl">
              Seu planejamento semanal
            </h2>
            <p className="mt-1 text-sm">Um dia de cada vez, a semana toda à vista.</p>
          </div>
        </div>
        <div className="bg-card grid min-w-0 overflow-hidden rounded-xl border lg:grid-cols-[280px_minmax(0,1fr)]">
          <aside className="border-b p-4 lg:border-r lg:border-b-0" aria-label="Escolher período">
            <button
              type="button"
              id="home-calendar-toggle"
              aria-expanded={vm.calendarExpanded}
              aria-controls="home-month-picker"
              onClick={vm.toggleCalendar}
              className="text-primary flex min-h-11 w-full items-center justify-between gap-3 text-sm font-semibold lg:hidden"
            >
              Escolher outra data <ChevronDown size={17} aria-hidden="true" />
            </button>
            <div
              id="home-month-picker"
              className={vm.calendarExpanded ? "block" : "hidden lg:block"}
            >
              <Calendar
                mode="single"
                required
                locale={ptBR}
                weekStartsOn={1}
                month={vm.month}
                onMonthChange={vm.setMonth}
                today={vm.todayDate}
                selected={vm.selectedCalendarDate}
                onSelect={(date) => void vm.onCalendarSelect(date)}
                disabled={vm.busy}
                modifiers={{ displayedWeek: { from: vm.weekStartDate, to: vm.weekEndDate } }}
                modifiersClassNames={{ displayedWeek: "bg-primary-soft" }}
                className="mx-auto bg-transparent [--cell-size:2rem]"
              />
              <p className="text-muted-foreground mx-auto mt-4 max-w-60 text-xs leading-relaxed">
                Escolha uma data para consultar aquela semana. Toque em uma refeição para ver os
                detalhes do dia.
              </p>
              <nav
                aria-label="Atalhos do aplicativo"
                className="mt-5 flex flex-wrap gap-x-4 gap-y-2 border-t pt-4 text-sm lg:flex-col"
              >
                <Link href="/formulario" className="hover:text-primary py-1">
                  Formulário alimentar
                </Link>
                <Link href="/ingredientes" className="hover:text-primary py-1">
                  Ingredientes
                </Link>
                <Link href="/novos-ingredientes" className="hover:text-primary py-1">
                  Novos ingredientes
                </Link>
              </nav>
            </div>
          </aside>
          <div className="min-w-0" aria-busy={vm.busy}>
            <div className="flex flex-wrap items-center justify-between gap-3 border-b p-4">
              <h3 className="text-base font-semibold tabular-nums" aria-live="polite">
                {vm.weekLabel}
              </h3>
              <div className="flex items-center gap-1">
                <Button
                  size="sm"
                  variant="ghost"
                  aria-label="Semana anterior"
                  disabled={vm.busy}
                  onClick={() => void vm.prevWeek()}
                >
                  <ChevronLeft size={18} aria-hidden="true" />
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  disabled={vm.busy}
                  onClick={() => void vm.currentWeek()}
                >
                  Hoje
                </Button>
                <Button
                  size="sm"
                  variant="ghost"
                  aria-label="Próxima semana"
                  disabled={vm.busy}
                  onClick={() => void vm.nextWeek()}
                >
                  <ChevronRight size={18} aria-hidden="true" />
                </Button>
              </div>
            </div>

            {vm.error && (
              <div role="alert" className="bg-warning-soft m-4 rounded-lg p-4 text-sm">
                <p>{vm.error}</p>
                <div className="mt-3 flex flex-wrap items-center gap-4">
                  <Button
                    size="sm"
                    variant="outline"
                    disabled={vm.busy}
                    onClick={() => void vm.retry()}
                  >
                    Tentar novamente
                  </Button>
                  <Link href="/login" className="underline underline-offset-4">
                    Entrar novamente
                  </Link>
                </div>
              </div>
            )}
            {vm.busy && (
              <LoadingIndicator
                compact
                message="Atualizando seu planejamento…"
                className="px-4 py-3"
              />
            )}
            {vm.notice && (
              <p role="status" className="text-herb bg-herb-soft mx-4 mt-4 rounded-lg p-3 text-sm">
                {vm.notice}
              </p>
            )}
            {vm.workspace && !vm.selectedDay && (
              <div className="border-b px-5 py-6">
                <h3 className="text-lg">
                  {vm.emptyWeek
                    ? "Uma semana de possibilidades."
                    : "Este dia ainda está em branco."}
                </h3>
                <p className="text-muted-foreground mt-2 max-w-xl text-sm">
                  {vm.profileBlocked
                    ? "Seu perfil precisa de revisão antes de gerar refeições. Consulte as orientações no formulário alimentar."
                    : !vm.canGenerate
                      ? "Preencha seu perfil alimentar para gerar um planejamento com suas preferências e restrições."
                      : vm.emptyWeek
                        ? "Você ainda não tem refeições planejadas nesta semana. Vamos preparar seu cardápio?"
                        : "Gere as refeições deste dia. Os outros dias da semana serão preservados."}
                </p>
                <div className="mt-4">
                  {vm.canGenerate ? (
                    <Button
                      disabled={vm.busy}
                      loading={vm.busy}
                      loadingLabel="Gerando…"
                      onClick={() => void vm.generate()}
                    >
                      <Plus size={17} aria-hidden="true" />
                      {vm.emptyWeek ? "Gerar planejamento semanal" : "Gerar planejamento do dia"}
                    </Button>
                  ) : (
                    <Link
                      href="/formulario"
                      className="bg-primary text-primary-foreground inline-flex min-h-12 items-center gap-2 rounded-xl px-5 py-3 text-sm font-semibold hover:bg-[var(--primary-hover)]"
                    >
                      {vm.profileBlocked ? "Revisar perfil alimentar" : "Gerar meu planejamento"}
                      <ArrowRight size={16} aria-hidden="true" />
                    </Link>
                  )}
                </div>
              </div>
            )}
            {vm.workspace && <HomeWeekBoard vm={vm} />}
            {!vm.workspace && !vm.busy && (
              <p className="text-muted-foreground p-5 text-sm">
                Seu calendário aparecerá aqui quando a conexão for restabelecida.
              </p>
            )}
          </div>
        </div>
      </section>
      <HomeDayDetails vm={vm} />
    </main>
  );
}
