"use client";

import { CalendarDays, ChevronLeft, ChevronRight, RefreshCw, Trash2 } from "lucide-react";
import { useState } from "react";

import { Alert } from "@/components/atoms/alert";
import { Button } from "@/components/atoms/button";
import { Card } from "@/components/atoms/card";
import { Label } from "@/components/atoms/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/atoms/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/atoms/tabs";
import { EmptyState } from "@/components/molecules/planner-feedback";
import { AgentMealCard } from "@/features/planning/components/molecules/agent-meal-card";
import { canPlanProfile } from "@/features/planning/model/can-plan-profile";
import { POLITICAS_PLANEJADOR, REFEICOES_AGENTE } from "@/features/planning/model/catalog";
import { getWeekDays } from "@/features/planning/model/guardian-preview";
import type {
  GrupoAlimento,
  PerfilPlanejador,
  PlanejamentoDiario,
  PoliticaPlanejador,
  RefeicaoChave,
} from "@/features/planning/model/planning.types";
import { cn } from "@/lib/utils";

interface WeeklyPlannerViewProps {
  profile: PerfilPlanejador | null;
  weekStart: string;
  selectedDate: string;
  daysByDate: Record<string, PlanejamentoDiario>;
  politica: PoliticaPlanejador;
  busyAction: string | null;
  onSelectDate: (dateIso: string) => void;
  onChangePolitica: (politica: PoliticaPlanejador) => void;
  onPrevWeek: () => void;
  onNextWeek: () => void;
  onCurrentWeek: () => void;
  onGenerateWeek: () => void;
  onGenerateDay: (dateIso: string) => void;
  onDeleteDay: (dateIso: string) => void;
  onChooseOption: (dateIso: string, refeicao: RefeicaoChave, posicao: number) => void;
  onOpenSubstitutes: (
    dateIso: string,
    refeicao: RefeicaoChave,
    posicao: number,
    grupo: GrupoAlimento,
    originalLabel: string,
  ) => void;
  onGoToCadastro: () => void;
}

function formatDayShort(dateIso: string) {
  return new Intl.DateTimeFormat("pt-BR", {
    weekday: "short",
    day: "2-digit",
    month: "2-digit",
    timeZone: "UTC",
  }).format(new Date(`${dateIso}T12:00:00Z`));
}

function formatDayLong(dateIso: string) {
  return new Intl.DateTimeFormat("pt-BR", {
    weekday: "long",
    day: "numeric",
    month: "long",
    timeZone: "UTC",
  }).format(new Date(`${dateIso}T12:00:00Z`));
}

export function WeeklyPlannerView({
  profile,
  weekStart,
  selectedDate,
  daysByDate,
  politica,
  busyAction,
  onSelectDate,
  onChangePolitica,
  onPrevWeek,
  onNextWeek,
  onCurrentWeek,
  onGenerateWeek,
  onGenerateDay,
  onDeleteDay,
  onChooseOption,
  onOpenSubstitutes,
  onGoToCadastro,
}: WeeklyPlannerViewProps) {
  const [viewMode, setViewMode] = useState<"day" | "week">("day");
  const [viewedOptionByMeal, setViewedOptionByMeal] = useState<Record<string, number>>({});
  const weekDates = getWeekDays(weekStart);
  const selectedDay = daysByDate[selectedDate];
  const busy = busyAction !== null;
  const blocked = !canPlanProfile(profile);
  const hasRevalidationNeeded = weekDates.some((d) => daysByDate[d]?.precisa_revalidacao);
  const avisosCanonicos = [
    ...new Set([...(selectedDay?.avisos ?? []), ...(selectedDay?.avisos_metas ?? [])]),
  ];

  function getOptionIndex(dateIso: string, refeicao: RefeicaoChave, chosen: number | null) {
    const key = `${dateIso}:${refeicao}`;
    return viewedOptionByMeal[key] ?? chosen ?? 0;
  }

  return (
    <div className="space-y-6">
      <Card className="flex flex-wrap items-end justify-between gap-4 p-5">
        <div className="space-y-1">
          <div className="text-herb flex items-center gap-2 text-xs font-semibold uppercase">
            <CalendarDays className="size-4" aria-hidden="true" />
            Planejamentos diários salvos (visão semanal)
          </div>
          <h2 className="text-xl font-semibold">
            {formatDayShort(weekDates[0]!)} até {formatDayShort(weekDates[6]!)}
          </h2>
          <div className="flex flex-wrap gap-2 pt-1">
            <Button type="button" size="sm" variant="outline" disabled={busy} onClick={onPrevWeek}>
              <ChevronLeft className="size-4" aria-hidden="true" />
              Semana anterior
            </Button>
            <Button
              type="button"
              size="sm"
              variant="outline"
              disabled={busy}
              onClick={onCurrentWeek}
            >
              Hoje
            </Button>
            <Button type="button" size="sm" variant="outline" disabled={busy} onClick={onNextWeek}>
              Próxima semana
              <ChevronRight className="size-4" aria-hidden="true" />
            </Button>
          </div>
        </div>

        <div className="flex flex-wrap items-end gap-3">
          <div className="space-y-1.5">
            <Label htmlFor="planner-politica">Política de recomendação</Label>
            <Select
              value={politica}
              disabled={busy}
              onValueChange={(value) => onChangePolitica(value as PoliticaPlanejador)}
            >
              <SelectTrigger id="planner-politica" className="min-w-52">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {POLITICAS_PLANEJADOR.map((item) => (
                  <SelectItem key={item.id} value={item.id}>
                    {item.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <Button
            type="button"
            variant="mouse"
            loading={busyAction === "generate-week"}
            loadingLabel="Gerando 7 dias…"
            disabled={busy || blocked}
            onClick={onGenerateWeek}
          >
            <RefreshCw className="size-4" aria-hidden="true" />
            Gerar semana (7 dias)
          </Button>
        </div>
      </Card>

      {blocked && (
        <Alert>
          <strong>Cadastro necessário ou bloqueado pelo Guardião.</strong>
          <p className="mt-1 text-xs">
            Preencha e salve um perfil válido na aba Cadastro para gerar os planejamentos diários.
          </p>
          <Button
            type="button"
            size="sm"
            variant="outline"
            className="mt-3"
            onClick={onGoToCadastro}
          >
            Ir para o cadastro
          </Button>
        </Alert>
      )}

      {hasRevalidationNeeded && (
        <Alert>
          <strong>Seu perfil ou restrições mudaram desde a geração desta semana.</strong>
          <p className="mt-1 text-xs">
            Regere a semana ou o dia desejado para aplicar as restrições atualizadas.
          </p>
        </Alert>
      )}

      <Tabs
        value={viewMode}
        onValueChange={(value) => setViewMode(value as "day" | "week")}
        className="space-y-5"
      >
        <TabsList aria-label="Modo de visualização do cardápio">
          <TabsTrigger value="day">Por dia</TabsTrigger>
          <TabsTrigger value="week">Semana</TabsTrigger>
        </TabsList>

        <TabsContent value="day" className="space-y-5">
          <div
            role="group"
            aria-label="Dias da semana"
            className="grid grid-cols-2 gap-2 sm:grid-cols-4 md:grid-cols-7"
          >
            {weekDates.map((dateIso) => {
              const saved = Boolean(daysByDate[dateIso]);
              const active = selectedDate === dateIso;
              return (
                <Button
                  key={dateIso}
                  type="button"
                  variant="outline"
                  aria-pressed={active}
                  className={cn(
                    "h-auto min-h-14 flex-col gap-0.5 px-2 py-2 text-xs",
                    active && "border-herb bg-herb-soft text-herb",
                  )}
                  onClick={() => onSelectDate(dateIso)}
                >
                  <span className="font-semibold capitalize">{formatDayShort(dateIso)}</span>
                  <span className="text-muted-foreground text-[11px]">
                    {saved ? "Salvo" : "Sem plano"}
                  </span>
                </Button>
              );
            })}
          </div>

          {selectedDay ? (
            <section className="space-y-4" aria-label={`Cardápio de ${selectedDay.data}`}>
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h3 className="text-xl font-semibold capitalize">
                    {formatDayLong(selectedDay.data)}
                  </h3>
                  <p className="text-muted-foreground text-sm">
                    Região {selectedDay.regiao} · Meta: {Math.round(selectedDay.energia_dia_kcal)}{" "}
                    kcal ({selectedDay.metodo_energia}) · Versão {selectedDay.versao}
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    disabled={busy || blocked}
                    loading={busyAction === `generate-day:${selectedDay.data}`}
                    onClick={() => onGenerateDay(selectedDay.data)}
                  >
                    <RefreshCw className="size-4" aria-hidden="true" />
                    Regerar dia
                  </Button>
                  <Button
                    type="button"
                    size="sm"
                    variant="ghost"
                    disabled={busy}
                    loading={busyAction === `delete:${selectedDay.data}`}
                    onClick={() => onDeleteDay(selectedDay.data)}
                  >
                    <Trash2 className="size-4" aria-hidden="true" />
                    Remover dia
                  </Button>
                </div>
              </div>

              {avisosCanonicos.length > 0 && (
                <Alert>
                  <ul className="list-disc space-y-1 pl-5 text-xs">
                    {avisosCanonicos.map((aviso) => (
                      <li key={aviso}>{aviso}</li>
                    ))}
                  </ul>
                </Alert>
              )}

              <div className="grid gap-4 md:grid-cols-2">
                {REFEICOES_AGENTE.map(({ key }) => {
                  const meal = selectedDay.refeicoes[key];
                  if (!meal) return null;
                  const viewKey = `${selectedDay.data}:${key}`;
                  const index = getOptionIndex(selectedDay.data, key, meal.posicao_escolhida);
                  return (
                    <AgentMealCard
                      key={key}
                      refeicaoKey={key}
                      dataIso={selectedDay.data}
                      meal={meal}
                      busy={busy || blocked || selectedDay.precisa_revalidacao}
                      selectedOptionIndex={index}
                      onSelectOptionView={(nextIndex) =>
                        setViewedOptionByMeal((prev) => ({ ...prev, [viewKey]: nextIndex }))
                      }
                      onChooseOption={(pos) => onChooseOption(selectedDay.data, key, pos)}
                      onOpenSubstitutes={(pos, grupo, label) =>
                        onOpenSubstitutes(selectedDay.data, key, pos, grupo, label)
                      }
                    />
                  );
                })}
              </div>
            </section>
          ) : (
            <EmptyState
              title="Nenhum planejamento salvo para este dia"
              description="Gere este dia individualmente ou gere os 7 dias da semana para salvar na tabela de planejamentos diários."
            >
              {!blocked && (
                <Button
                  type="button"
                  disabled={busy}
                  loading={busyAction === `generate-day:${selectedDate}`}
                  onClick={() => onGenerateDay(selectedDate)}
                >
                  Gerar planejamento para {formatDayShort(selectedDate)}
                </Button>
              )}
            </EmptyState>
          )}
        </TabsContent>

        <TabsContent value="week">
          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
            {weekDates.map((dateIso) => {
              const dia = daysByDate[dateIso];
              return (
                <Card key={dateIso} className="flex flex-col gap-3 p-4">
                  <div className="flex items-center justify-between gap-2 border-b pb-2">
                    <div>
                      <h3 className="font-semibold capitalize">{formatDayShort(dateIso)}</h3>
                      <p className="text-muted-foreground text-xs">{dateIso}</p>
                    </div>
                    {dia && (
                      <span className="text-herb text-xs font-semibold tabular-nums">
                        {Math.round(dia.energia_dia_kcal)} kcal
                      </span>
                    )}
                  </div>

                  {dia ? (
                    <ul className="space-y-2 text-xs">
                      {REFEICOES_AGENTE.map(({ key, label }) => {
                        const meal = dia.refeicoes[key];
                        if (!meal) return null;
                        const idx = meal.posicao_escolhida ?? 0;
                        const opcao = meal.opcoes[idx];
                        return (
                          <li key={key} className="bg-muted/60 rounded-lg p-2">
                            <div className="font-semibold">
                              {label}
                              {meal.posicao_escolhida !== null ? " (escolhida)" : ""}
                            </div>
                            {meal.sem_opcoes_seguras || !opcao ? (
                              <span className="text-muted-foreground">Sem opções seguras</span>
                            ) : (
                              <span className="text-muted-foreground">
                                {opcao.itens.map((item) => item.alimento).join(" · ")}
                              </span>
                            )}
                          </li>
                        );
                      })}
                    </ul>
                  ) : (
                    <p className="text-muted-foreground text-xs">Sem planejamento salvo.</p>
                  )}

                  <div className="mt-auto pt-2">
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      className="w-full"
                      onClick={() => {
                        onSelectDate(dateIso);
                        setViewMode("day");
                      }}
                    >
                      {dia ? "Abrir dia" : "Selecionar dia"}
                    </Button>
                  </div>
                </Card>
              );
            })}
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
}
