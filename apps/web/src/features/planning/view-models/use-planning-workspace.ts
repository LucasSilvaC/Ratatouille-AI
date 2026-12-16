"use client";

import { useMemo, useState } from "react";

import { canPlanProfile } from "../model/can-plan-profile";
import { METODO_ENERGIA_PADRAO } from "../model/catalog";
import {
  avaliarCadastroLocal,
  emptyCadastroForm,
  getTodayIso,
  getWeekStartIso,
  shiftWeekIso,
} from "../model/guardian-preview";
import type {
  CadastroForm,
  GrupoAlimento,
  MetodoEnergia,
  PerfilPlanejador,
  PlanejamentoDiario,
  PlanningWorkspaceData,
  PoliticaPlanejador,
  RefeicaoChave,
  ResultadoSubstitutos,
  TipoNaoMisturar,
} from "../model/planning.types";

import { usePlanningRuntime } from "./planning-runtime";

export type InitialWorkspaceInput =
  { ok: true; data: PlanningWorkspaceData } | { ok: false; message: string };

export interface SubstituteDialogState {
  data: string;
  refeicao: RefeicaoChave;
  posicao: number;
  grupo: GrupoAlimento;
  originalLabel: string;
  loading: boolean;
  error: string;
  resultado: ResultadoSubstitutos | null;
}

function indexDays(dias: PlanejamentoDiario[]): Record<string, PlanejamentoDiario> {
  return Object.fromEntries(dias.map((dia) => [dia.data, dia]));
}

export function usePlanningWorkspace(initialData: InitialWorkspaceInput) {
  const runtime = usePlanningRuntime();
  const {
    chooseMealOptionAction,
    deleteDayAction,
    generateWeekAction,
    loadPlanningWorkspaceAction,
    loadSubstitutesAction,
    saveProfileAction,
    swapIngredientAction,
  } = runtime.actions;
  const initialWeekStart = initialData.ok ? initialData.data.semana.inicio : getWeekStartIso();
  const initialDays = initialData.ok ? indexDays(initialData.data.semana.dias) : {};
  const initialPerfil = initialData.ok ? initialData.data.perfilEnvelope.perfil : null;
  const hasSavedDays = Object.keys(initialDays).length > 0;

  const [activeTab, setActiveTab] = useState<"cadastro" | "semana">(
    hasSavedDays ? "semana" : "cadastro",
  );
  const [weekStart, setWeekStart] = useState(initialWeekStart);
  const [selectedDate, setSelectedDate] = useState(() => {
    const today = getTodayIso();
    return initialDays[today] ? today : (Object.keys(initialDays).sort()[0] ?? initialWeekStart);
  });

  const [profile, setProfile] = useState<PerfilPlanejador | null>(initialPerfil);
  const [form, setForm] = useState<CadastroForm>(
    () => initialPerfil?.cadastro ?? emptyCadastroForm(),
  );
  const [naoMisturar, setNaoMisturar] = useState<[TipoNaoMisturar, TipoNaoMisturar][]>(
    () => initialPerfil?.nao_misturar ?? [],
  );
  const metodo: MetodoEnergia = METODO_ENERGIA_PADRAO;
  const [politica, setPolitica] = useState<PoliticaPlanejador>("bandit");
  const [daysByDate, setDaysByDate] = useState<Record<string, PlanejamentoDiario>>(initialDays);

  const [busyAction, setBusyAction] = useState<string | null>(null);
  const [error, setError] = useState(initialData.ok ? "" : initialData.message);
  const [notice, setNotice] = useState("");
  const [substituteDialog, setSubstituteDialog] = useState<SubstituteDialogState | null>(null);

  const guardianPreview = useMemo(
    () => avaliarCadastroLocal(form, naoMisturar, metodo),
    [form, naoMisturar, metodo],
  );

  function applyProfile(saved: PerfilPlanejador | null) {
    setProfile(saved);
    if (saved) {
      setForm(saved.cadastro);
      setNaoMisturar(saved.nao_misturar);
    }
  }

  async function refreshWeek(referenceDate = weekStart) {
    setBusyAction("load");
    setError("");
    const result = await loadPlanningWorkspaceAction(referenceDate);
    setBusyAction(null);
    if (!result.ok) {
      setError(result.message);
      return;
    }
    applyProfile(result.data.perfilEnvelope.perfil);
    const indexed = indexDays(result.data.semana.dias);
    setWeekStart(result.data.semana.inicio);
    setDaysByDate(indexed);
    setSelectedDate((current) =>
      current >= result.data.semana.inicio && current <= result.data.semana.fim
        ? current
        : result.data.semana.inicio,
    );
  }

  async function saveProfile(): Promise<PerfilPlanejador | null> {
    setBusyAction("save-profile");
    setError("");
    setNotice("");
    const result = await saveProfileAction({
      cadastro: form,
      nao_misturar: naoMisturar,
      metodo,
      ...(profile ? { versao: profile.versao } : {}),
    });
    setBusyAction(null);
    if (!result.ok) {
      if (result.code === "conflict") await reloadConflict();
      setError(result.message);
      return null;
    }
    const saved = result.data.perfil;
    if (saved?.restricoes_versao !== profile?.restricoes_versao) {
      setDaysByDate((current) =>
        Object.fromEntries(
          Object.entries(current).map(([date, day]) => [
            date,
            { ...day, precisa_revalidacao: true },
          ]),
        ),
      );
      setSubstituteDialog(null);
    }
    applyProfile(saved);
    if (saved?.avaliacao.status === "BLOQUEIA") {
      setNotice("Cadastro salvo com restrição de atendimento pelo Guardião.");
    } else {
      setNotice(
        runtime.isDemo
          ? "Perfil salvo apenas neste navegador."
          : "Perfil nutricional salvo com sucesso.",
      );
    }
    return saved;
  }

  async function generateWeek(startDate = weekStart, approvedProfile = profile): Promise<boolean> {
    if (!canPlanProfile(approvedProfile)) return false;
    setBusyAction("generate-week");
    setError("");
    setNotice("");
    const result = await generateWeekAction({
      data_inicio: startDate,
      quantidade_dias: 7,
      politica,
    });
    setBusyAction(null);
    if (!result.ok) {
      setError(result.message);
      return false;
    }
    const merged = indexDays(result.data.dias);
    setDaysByDate((prev) => ({ ...prev, ...merged }));
    setWeekStart(result.data.inicio);
    setSelectedDate(result.data.dias[0]?.data ?? result.data.inicio);
    setActiveTab("semana");
    setNotice(
      runtime.isDemo
        ? "Semana de exemplo salva neste navegador."
        : "Cardápio da semana gerado e salvo no servidor.",
    );
    return true;
  }

  async function saveProfileAndGenerateWeek(): Promise<boolean> {
    const saved = await saveProfile();
    if (!canPlanProfile(saved)) return false;
    return generateWeek(weekStart, saved);
  }

  async function generateSingleDay(dateIso: string) {
    if (!canPlanProfile(profile)) return;
    setBusyAction(`generate-day:${dateIso}`);
    setError("");
    setNotice("");
    const result = await generateWeekAction({
      data_inicio: dateIso,
      quantidade_dias: 1,
      politica,
    });
    setBusyAction(null);
    if (!result.ok) {
      if (result.code === "conflict") await reloadConflict();
      setError(result.message);
      return;
    }
    setDaysByDate((prev) => ({ ...prev, ...indexDays(result.data.dias) }));
    setSelectedDate(dateIso);
    setNotice(`Dia ${dateIso} atualizado.`);
  }

  async function chooseOption(dateIso: string, refeicao: RefeicaoChave, posicao: number) {
    const dia = daysByDate[dateIso];
    if (!canUseDay(dia)) return;
    setBusyAction(`choose:${dateIso}:${refeicao}`);
    setError("");
    setNotice("");
    const result = await chooseMealOptionAction({
      data: dateIso,
      versao: dia.versao,
      refeicao,
      posicao,
    });
    setBusyAction(null);
    if (!result.ok) {
      if (result.code === "conflict" || result.code === "not_found") await reloadConflict();
      setError(result.message);
      return;
    }
    setDaysByDate((prev) => ({ ...prev, [dateIso]: result.data }));
    setNotice("Opção registrada nas suas preferências.");
  }

  async function openSubstitutes(
    dateIso: string,
    refeicao: RefeicaoChave,
    posicao: number,
    grupo: GrupoAlimento,
    originalLabel: string,
  ) {
    if (!canUseDay(daysByDate[dateIso])) return;
    setSubstituteDialog({
      data: dateIso,
      refeicao,
      posicao,
      grupo,
      originalLabel,
      loading: true,
      error: "",
      resultado: null,
    });
    const result = await loadSubstitutesAction({
      data: dateIso,
      refeicao,
      posicao,
      grupo,
      n: 6,
    });
    if (!result.ok && (result.code === "conflict" || result.code === "not_found")) {
      await reloadConflict();
      setError(result.message);
      return;
    }
    setSubstituteDialog((current) => {
      if (!current) return null;
      if (!result.ok) return { ...current, loading: false, error: result.message };
      return { ...current, loading: false, resultado: result.data };
    });
  }

  function closeSubstitutes() {
    if (substituteDialog?.loading) return;
    setSubstituteDialog(null);
  }

  async function confirmSwap(codigoNovo: string) {
    if (!substituteDialog) return;
    const dia = daysByDate[substituteDialog.data];
    if (!canUseDay(dia)) {
      setSubstituteDialog(null);
      return;
    }
    setSubstituteDialog((current) => (current ? { ...current, loading: true, error: "" } : null));
    const result = await swapIngredientAction({
      data: substituteDialog.data,
      versao: dia.versao,
      refeicao: substituteDialog.refeicao,
      posicao: substituteDialog.posicao,
      grupo: substituteDialog.grupo,
      codigo_novo: codigoNovo,
    });
    if (!result.ok) {
      if (result.code === "conflict" || result.code === "not_found") {
        await reloadConflict();
        setError(result.message);
        return;
      }
      setSubstituteDialog((current) =>
        current ? { ...current, loading: false, error: result.message } : null,
      );
      return;
    }
    setDaysByDate((prev) => ({ ...prev, [result.data.data]: result.data }));
    setSubstituteDialog(null);
    setNotice("Substituição validada e salva no planejamento diário.");
  }

  async function deleteDay(dateIso: string) {
    const dia = daysByDate[dateIso];
    if (!dia) return;
    setBusyAction(`delete:${dateIso}`);
    setError("");
    const result = await deleteDayAction(dateIso, dia.versao);
    setBusyAction(null);
    if (!result.ok) {
      setError(result.message);
      return;
    }
    setDaysByDate((prev) => {
      const next = { ...prev };
      delete next[dateIso];
      return next;
    });
    setNotice(`Planejamento de ${dateIso} removido.`);
  }

  function canUseDay(day: PlanejamentoDiario | undefined): day is PlanejamentoDiario {
    if (!day) return false;
    if (day.precisa_revalidacao || !canPlanProfile(profile)) {
      setError(
        "Planejamento desatualizado ou perfil pendente. Revise o perfil e regenere este dia antes de escolher ou trocar alimentos.",
      );
      return false;
    }
    return true;
  }

  async function reloadConflict() {
    setSubstituteDialog(null);
    setDaysByDate((current) =>
      Object.fromEntries(
        Object.entries(current).map(([date, day]) => [date, { ...day, precisa_revalidacao: true }]),
      ),
    );
    try {
      const result = await loadPlanningWorkspaceAction(weekStart);
      if (result.ok) {
        setProfile(result.data.perfilEnvelope.perfil);
        setDaysByDate(indexDays(result.data.semana.dias));
      }
    } catch {
      setError("Recarregue o planejamento antes de revisar uma nova alteração.");
    }
  }

  return {
    activeTab,
    setActiveTab,
    weekStart,
    selectedDate,
    setSelectedDate,
    profile,
    form,
    setForm,
    naoMisturar,
    setNaoMisturar,
    metodo,
    politica,
    setPolitica,
    daysByDate,
    busyAction,
    error,
    notice,
    guardianPreview,
    substituteDialog,
    saveProfile,
    saveProfileAndGenerateWeek,
    generateWeek,
    generateSingleDay,
    chooseOption,
    openSubstitutes,
    closeSubstitutes,
    confirmSwap,
    deleteDay,
    refreshWeek,
    prevWeek: () => refreshWeek(shiftWeekIso(weekStart, -1)),
    nextWeek: () => refreshWeek(shiftWeekIso(weekStart, 1)),
    goToCurrentWeek: () => refreshWeek(getWeekStartIso()),
  };
}
