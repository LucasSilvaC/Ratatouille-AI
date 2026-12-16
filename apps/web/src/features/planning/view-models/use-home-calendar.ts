"use client";

import { useEffect, useRef, useState } from "react";

import { usePlanningRuntime } from "./planning-runtime";

import { canPlanProfile } from "@/features/planning/model/can-plan-profile";
import {
  getWeekDays,
  getWeekStartIso,
  shiftWeekIso,
} from "@/features/planning/model/guardian-preview";
import {
  addDaysIso,
  calendarDate,
  calendarIso,
  dateLabel,
  mealPreview,
  pickNextMeal,
  resolveCalendarMeals,
  waitLabel,
} from "@/features/planning/model/home-calendar";
import type { PlanejamentoDiario, RefeicaoChave } from "@/features/planning/model/planning.types";
import { useMealSubstitution } from "@/features/planning/view-models/use-meal-substitution";
import { usePlanningPreferences } from "@/features/planning/view-models/use-planning-preferences";
import type { InitialWorkspaceInput } from "@/features/planning/view-models/use-planning-workspace";

function pickNearPlans(
  dias: readonly PlanejamentoDiario[],
  today: string,
  tomorrow: string,
  current: Record<string, PlanejamentoDiario>,
): Record<string, PlanejamentoDiario> {
  const next = { ...current };
  for (const day of dias) if (day.data === today || day.data === tomorrow) next[day.data] = day;
  return next;
}

export function useHomeCalendar(
  initialData: InitialWorkspaceInput,
  today: string,
  accountName: string | null = null,
) {
  const runtime = usePlanningRuntime();
  const { generateWeekAction, loadPlanningWorkspaceAction } = runtime.actions;
  const [workspace, setWorkspaceState] = useState(initialData.ok ? initialData.data : null);
  const tomorrow = addDaysIso(today, 1);
  // Today's and tomorrow's plans are kept even while another week is displayed.
  const [nearPlans, setNearPlans] = useState(() =>
    pickNearPlans(initialData.ok ? initialData.data.semana.dias : [], today, tomorrow, {}),
  );

  function setWorkspace(next: NonNullable<typeof workspace>) {
    setWorkspaceState(next);
    setNearPlans((current) => pickNearPlans(next.semana.dias, today, tomorrow, current));
  }
  const [weekStart, setWeekStart] = useState(
    initialData.ok ? initialData.data.semana.inicio : getWeekStartIso(today),
  );
  const [selectedDate, setSelectedDate] = useState(today);
  const [month, setMonth] = useState(calendarDate(today));
  const [calendarExpanded, setCalendarExpanded] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(initialData.ok ? "" : initialData.message);
  const requestedDate = useRef(today);
  const profile = workspace?.perfilEnvelope.perfil;
  const canGenerate = canPlanProfile(profile);
  const [notice, setNotice] = useState("");
  const [regenerationReview, setRegenerationReview] = useState(false);
  const [expandedMeal, setExpandedMeal] = useState<RefeicaoChave | null>(null);
  const [mealFilter, setMealFilter] = useState<RefeicaoChave | "todas">("todas");
  // Client clock only: set after mount so server and client render the same markup.
  const [nowMinutes, setNowMinutes] = useState<number | null>(null);

  useEffect(() => {
    const tick = () => {
      const now = new Date();
      setNowMinutes(now.getHours() * 60 + now.getMinutes());
    };
    tick();
    const timer = window.setInterval(tick, 60_000);
    return () => window.clearInterval(timer);
  }, []);

  async function refreshWorkspace() {
    setBusy(true);
    try {
      const result = await loadPlanningWorkspaceAction(selectedDate);
      if (result.ok) setWorkspace(result.data);
      else setError(result.message);
    } catch {
      setError("Não foi possível atualizar perfil e dias. Recarregue o planejamento.");
    } finally {
      setBusy(false);
    }
  }

  async function refreshAfterPreferences() {
    if (workspace) {
      setWorkspaceState({
        ...workspace,
        semana: {
          ...workspace.semana,
          dias: workspace.semana.dias.map((day) => ({ ...day, precisa_revalidacao: true })),
        },
      });
      setNearPlans({});
    }
    await refreshWorkspace();
  }

  const preferences = usePlanningPreferences(profile?.sessao_ativa_id, refreshAfterPreferences);
  const substitution = useMealSubstitution({
    canUseDay: canGenerate && !busy,
    onSaved: (day) => {
      if (!workspace) return;
      setWorkspace({
        ...workspace,
        semana: {
          ...workspace.semana,
          dias: workspace.semana.dias.map((current) => (current.data === day.data ? day : current)),
        },
      });
      setNotice("Substituição validada e salva no planejamento diário.");
    },
    onConflict: async () => {
      setError(
        "O planejamento mudou ou a troca não pôde ser confirmada. Revise e salve seu perfil alimentar e regenere o dia se ele estiver desatualizado.",
      );
      await refreshAfterPreferences();
    },
  });

  async function generate(regenerate = false, entireWeek = false) {
    if (!canGenerate || busy || !workspace) return;
    if (!regenerate && workspace.semana.dias.some((day) => day.data === selectedDate)) return;
    const emptyWeek = workspace.semana.dias.length === 0;
    const wholeWeek = (emptyWeek && !regenerate) || entireWeek;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const result = await generateWeekAction({
        data_inicio: wholeWeek ? weekStart : selectedDate,
        quantidade_dias: wholeWeek ? 7 : 1,
        politica: "bandit",
      });
      if (result.ok) {
        const merged = new Map(workspace.semana.dias.map((day) => [day.data, day]));
        result.data.dias.forEach((day) => merged.set(day.data, day));
        setWorkspace({ ...workspace, semana: { ...workspace.semana, dias: [...merged.values()] } });
        setNotice("Planejamento gerado e salvo. Sua semana está pronta para consultar.");
        const refreshed = await loadPlanningWorkspaceAction(selectedDate);
        if (refreshed?.ok) setWorkspace(refreshed.data);
        else setError("O dia foi gerado. Recarregue perfil e dias antes de ajustar preferências.");
      } else setError(result.message);
    } catch {
      setError(
        "A conexão falhou durante a geração. Recarregue a semana antes de tentar novamente.",
      );
    } finally {
      setBusy(false);
    }
  }

  async function selectDate(dateIso: string, force = false) {
    if (busy) return;
    requestedDate.current = dateIso;
    const nextWeek = getWeekStartIso(dateIso);
    if (!force && nextWeek === weekStart && workspace) {
      setSelectedDate(dateIso);
      setMonth(calendarDate(dateIso));
      return;
    }
    setBusy(true);
    setError("");
    try {
      const result = await loadPlanningWorkspaceAction(dateIso);
      if (result.ok) {
        setWorkspace(result.data);
        setWeekStart(result.data.semana.inicio);
        setSelectedDate(dateIso);
        setMonth(calendarDate(dateIso));
        setNotice("");
      } else setError(result.message);
    } catch {
      setError("A conexão falhou. Tente carregar a semana novamente.");
    } finally {
      setBusy(false);
    }
  }

  async function openMeal(dateIso: string, key: RefeicaoChave) {
    await selectDate(dateIso);
    setExpandedMeal(key);
    const reduceMotion = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    document
      .getElementById("home-day-overview")
      ?.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "start" });
  }

  const days = getWeekDays(weekStart);
  const daysByDate = new Map(workspace?.semana.dias.map((day) => [day.data, day]));
  const selectedDay = daysByDate.get(selectedDate);
  const meals = resolveCalendarMeals(workspace?.semana.dias ?? [], profile);
  const details = meals.map(({ key, label, tint, emoji, hour }) => ({
    ...mealPreview(selectedDay, key),
    label,
    tint,
    emoji,
    hour,
  }));
  const nextPick =
    nowMinutes === null
      ? null
      : pickNextMeal(
          resolveCalendarMeals(Object.values(nearPlans), profile),
          nearPlans[today],
          nearPlans[tomorrow],
          nowMinutes,
        );
  const nextMeal = nextPick && {
    ...mealPreview(nearPlans[nextPick.dateIso], nextPick.slot.key),
    dateIso: nextPick.dateIso,
    label: nextPick.slot.label,
    emoji: nextPick.slot.emoji,
    hour: nextPick.slot.hour,
    tint: nextPick.slot.tint,
    now: nextPick.when === "agora",
    wait: waitLabel(nextPick),
  };
  const plannedKcal = details.reduce((sum, item) => sum + (item.kcal ?? 0), 0);
  const targetKcal = Math.round(selectedDay?.energia_dia_kcal ?? 0);
  return {
    workspace,
    profileHref: `${runtime.basePath}/formulario`,
    isDemo: runtime.isDemo,
    meals,
    weekStart,
    selectedDate,
    selectedDay,
    busy,
    error,
    notice,
    selectDate,
    days,
    canGenerate,
    generate,
    preferences,
    substitution,
    regenerationReview,
    requestRegeneration: () => setRegenerationReview(true),
    cancelRegeneration: () => setRegenerationReview(false),
    confirmRegeneration: async () => {
      setRegenerationReview(false);
      await generate(true);
    },
    preparePreferences: async () => {
      await preferences.setOpen(false);
      setRegenerationReview(true);
    },
    month,
    setMonth,
    calendarExpanded,
    toggleCalendar: () => setCalendarExpanded((expanded) => !expanded),
    selectedCalendarDate: calendarDate(selectedDate),
    todayDate: calendarDate(today),
    weekEndDate: calendarDate(days[6]!),
    weekStartDate: calendarDate(weekStart),
    onCalendarSelect: (date: Date) => {
      if (calendarExpanded) {
        setCalendarExpanded(false);
        document.getElementById("home-calendar-toggle")?.focus();
      }
      return selectDate(calendarIso(date));
    },
    retry: () => selectDate(requestedDate.current, true),
    prevWeek: () => selectDate(shiftWeekIso(selectedDate, -1)),
    nextWeek: () => selectDate(shiftWeekIso(selectedDate, 1)),
    currentWeek: () => selectDate(today),
    emptyWeek: (workspace?.semana.dias.length ?? 0) === 0,
    weekLabel: `${dateLabel(weekStart, { day: "numeric", month: "short" })} — ${dateLabel(days[6]!, { day: "numeric", month: "short", year: "numeric" })}`,
    dayLabel: dateLabel(selectedDate, { weekday: "long", day: "numeric", month: "long" }),
    columns: days.map((iso) => ({
      iso,
      today: iso === today,
      selected: iso === selectedDate,
      label: dateLabel(iso, { weekday: "short" }),
      number: dateLabel(iso, { day: "2-digit" }),
      fullLabel: dateLabel(iso, { weekday: "long", day: "numeric", month: "long" }),
      meals: meals.map(({ key, label, tint, emoji }) => ({
        ...mealPreview(daysByDate.get(iso), key),
        label,
        tint,
        emoji,
      })),
    })),
    details,
    isToday: selectedDate === today,
    greetingName: profile?.cadastro.nome?.trim() || accountName,
    nextMeal,
    clockReady: nowMinutes !== null,
    dayEnergy: {
      planned: plannedKcal,
      target: targetKcal,
      percent: targetKcal > 0 ? Math.min(100, Math.round((plannedKcal / targetKcal) * 100)) : 0,
    },
    expandedMeal,
    toggleMeal: (key: RefeicaoChave) =>
      setExpandedMeal((current) => (current === key ? null : key)),
    openMeal,
    mealFilter,
    setMealFilter,
    visibleMeals: meals.filter((meal) => mealFilter === "todas" || meal.key === mealFilter),
    warnings: [...new Set([...(selectedDay?.avisos ?? []), ...(selectedDay?.avisos_metas ?? [])])],
    profileBlocked: !!profile && !canGenerate,
  };
}

export type HomeCalendarViewModel = ReturnType<typeof useHomeCalendar>;
