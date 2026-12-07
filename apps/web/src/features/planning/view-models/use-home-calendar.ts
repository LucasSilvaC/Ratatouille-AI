"use client";

import { useRef, useState } from "react";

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
  calendarDate,
  calendarIso,
  calendarMeals,
  dateLabel,
  mealPreview,
} from "@/features/planning/model/home-calendar";
import type { InitialWorkspaceInput } from "@/features/planning/view-models/use-planning-workspace";

export function useHomeCalendar(initialData: InitialWorkspaceInput, today: string) {
  const [workspace, setWorkspace] = useState(initialData.ok ? initialData.data : null);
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

  const days = getWeekDays(weekStart);
  const daysByDate = new Map(workspace?.semana.dias.map((day) => [day.data, day]));
  const selectedDay = daysByDate.get(selectedDate);
  return {
    workspace,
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
      meals: calendarMeals.map(({ key, label, tint }) => ({
        ...mealPreview(daysByDate.get(iso), key),
        label,
        tint,
      })),
    })),
    details: calendarMeals.map(({ key, label, tint }) => ({
      ...mealPreview(selectedDay, key),
      label,
      tint,
    })),
    warnings: [...new Set([...(selectedDay?.avisos ?? []), ...(selectedDay?.avisos_metas ?? [])])],
    profileBlocked: profile?.avaliacao.status === "BLOQUEIA",
  };
}

export type HomeCalendarViewModel = ReturnType<typeof useHomeCalendar>;
