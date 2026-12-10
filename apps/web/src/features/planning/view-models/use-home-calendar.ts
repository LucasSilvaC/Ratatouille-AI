"use client";

import { useEffect, useRef, useState } from "react";

import {
  generateWeekAction,
  loadPlanningWorkspaceAction,
} from "@/features/planning/actions/planning.action";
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
  const canGenerate = !!profile && profile.avaliacao.status !== "BLOQUEIA";
  const [notice, setNotice] = useState("");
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

  async function generate() {
    if (!canGenerate || busy || !workspace) return;
    if (workspace.semana.dias.some((day) => day.data === selectedDate)) return;
    const emptyWeek = workspace.semana.dias.length === 0;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const result = await generateWeekAction({
        data_inicio: emptyWeek ? weekStart : selectedDate,
        quantidade_dias: emptyWeek ? 7 : 1,
        politica: "bandit",
      });
      if (result.ok) {
        const merged = new Map(workspace.semana.dias.map((day) => [day.data, day]));
        result.data.dias.forEach((day) => merged.set(day.data, day));
        setWorkspace({ ...workspace, semana: { ...workspace.semana, dias: [...merged.values()] } });
        setNotice("Planejamento gerado e salvo. Sua semana está pronta para consultar.");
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
    profileBlocked: profile?.avaliacao.status === "BLOQUEIA",
  };
}

export type HomeCalendarViewModel = ReturnType<typeof useHomeCalendar>;
