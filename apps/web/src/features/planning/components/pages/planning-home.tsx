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
import { LoadingIndicator } from "@/components/molecules/loading-indicator";
import { JuiceGlass } from "@/features/planning/components/atoms/juice-glass";
import { NextMealCard } from "@/features/planning/components/molecules/next-meal-card";
import { PlanningRegenerationReview } from "@/features/planning/components/molecules/planning-regeneration-review";
import { HomeDayOverview } from "@/features/planning/components/organisms/home-day-overview";
import { HomeWeekBoard } from "@/features/planning/components/organisms/home-week-board";
import { PlanningPreferencesPanel } from "@/features/planning/components/organisms/planning-preferences-panel";
import { SubstituteDialog } from "@/features/planning/components/organisms/substitute-dialog";
import { useHomeCalendar } from "@/features/planning/view-models/use-home-calendar";
import type { InitialWorkspaceInput } from "@/features/planning/view-models/use-planning-workspace";
import { cn } from "@/lib/utils";

interface PlanningHomeProps {
  initialData: InitialWorkspaceInput;
  username: string | null;
  today: string;
}

export function PlanningHome({ initialData, username, today }: PlanningHomeProps) {
  const vm = useHomeCalendar(initialData, today, username);
  return (
    <main>
      <JuiceGlass />
      <section
        className="text-primary-foreground flex items-center lg:min-h-[calc(100svh-97px)]"
        aria-labelledby="home-hero-heading"
      >
        <div className="mx-auto grid w-full max-w-[1600px] min-w-0 items-center gap-8 px-4 py-10 sm:px-6 sm:py-16 md:px-12 lg:grid-cols-[minmax(0,1fr)_auto] lg:gap-12 lg:py-20">
          <div className="min-w-0 wrap-anywhere">
            <p className="mb-4 text-sm font-semibold tracking-[0.2em] uppercase opacity-90">
              Sua cozinha inteligente
            </p>
            <h1 id="home-hero-heading" className="max-w-3xl text-4xl leading-tight md:text-6xl">
              {vm.greetingName ? `Olá, ${vm.greetingName}!` : "Olá! Que bom ter você por aqui."}
            </h1>
            <p className="mt-5 max-w-xl text-lg leading-relaxed opacity-95 md:text-xl">
              Sua semana à mesa começa aqui. Refeições planejadas para você, um dia de cada vez.
            </p>
            <div className="mt-7 flex flex-col items-stretch gap-3 sm:mt-9 sm:flex-row sm:flex-wrap sm:items-center">
              <a
                href="#semana"
                className="bg-background text-foreground inline-flex min-h-12 items-center justify-center gap-2 rounded-full px-6 text-sm font-semibold shadow-lg transition-transform hover:-translate-y-0.5"
              >
                <CalendarDays size={18} aria-hidden="true" />
                Ver minha semana
              </a>
              <Link
                href={vm.profileHref}
                className="inline-flex min-h-12 items-center justify-center gap-2 rounded-full border border-current/40 px-6 text-sm font-semibold backdrop-blur-sm transition-colors hover:bg-white/10"
              >
                Meu perfil alimentar <ArrowRight size={16} aria-hidden="true" />
              </Link>
            </div>
          </div>
          {vm.clockReady && vm.workspace && (
            <NextMealCard
              meal={vm.nextMeal}
              disabled={vm.busy}
              onOpen={() => vm.nextMeal && void vm.openMeal(vm.nextMeal.dateIso, vm.nextMeal.key)}
              emptyHref={vm.canGenerate ? "#semana" : vm.profileHref}
              emptyLabel={
                vm.canGenerate ? "Gerar meu planejamento" : "Preencher meu perfil alimentar"
              }
            />
          )}
        </div>
      </section>

      <section
        id="semana"
        className="mx-auto max-w-[1600px] scroll-mt-4 space-y-8 px-4 py-12 md:px-8 md:py-16"
        aria-labelledby="home-calendar-heading"
      >
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 id="home-calendar-heading" className="text-primary-foreground text-2xl sm:text-3xl">
              Seu planejamento semanal
            </h2>
            <p className="text-primary-foreground mt-2 opacity-90">
              Um dia de cada vez, a semana toda à vista.
            </p>
          </div>
          {!vm.isDemo && (
            <PlanningPreferencesPanel
              vm={vm.preferences}
              disabled={vm.busy}
              canPrepare={vm.canGenerate}
              onPrepare={() => void vm.preparePreferences()}
            />
          )}
          {vm.isDemo && !vm.emptyWeek && (
            <Button
              disabled={vm.busy || !vm.canGenerate}
              onClick={() => void vm.generate(true, true)}
            >
              Gerar outra semana de exemplo
            </Button>
          )}
        </div>
        <HomeDayOverview vm={vm} />
        <div className="grid min-w-0 gap-8 lg:grid-cols-[280px_minmax(0,1fr)]">
          <aside
            aria-label="Escolher período"
            className="bg-card self-start rounded-2xl border p-4 shadow-sm"
          >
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
              className={cn(vm.calendarExpanded ? "block" : "hidden lg:block")}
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
                <Link href={vm.profileHref} className="hover:text-primary py-1">
                  Formulário alimentar
                </Link>
                {!vm.isDemo && (
                  <Link href="/ingredientes" className="hover:text-primary py-1">
                    Ingredientes
                  </Link>
                )}
                {!vm.isDemo && (
                  <Link href="/novos-ingredientes" className="hover:text-primary py-1">
                    Novos ingredientes
                  </Link>
                )}
              </nav>
            </div>
          </aside>
          <div
            className="bg-card min-w-0 overflow-hidden rounded-2xl border shadow-sm"
            aria-busy={vm.busy}
          >
            <div className="flex flex-wrap items-center justify-between gap-3 border-b p-4">
              <h3 className="text-base font-semibold tabular-nums" aria-live="polite">
                {vm.weekLabel}
              </h3>
              <div className="flex w-full items-center justify-between gap-1 sm:w-auto">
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
                <div className="mt-4 [&>a]:w-full [&>a]:text-center sm:[&>a]:w-auto [&>button]:w-full sm:[&>button]:w-auto">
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
                      href={vm.profileHref}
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
      <PlanningRegenerationReview vm={vm} />
      <SubstituteDialog
        state={vm.substitution.state}
        onClose={vm.substitution.close}
        onConfirmSwap={(code) => void vm.substitution.confirm(code)}
        onRegenerate={() => void vm.substitution.regenerate()}
        saving={vm.substitution.state?.saving}
        exhausted={vm.substitution.state?.exhausted}
        cancellableLoading
      />
    </main>
  );
}
