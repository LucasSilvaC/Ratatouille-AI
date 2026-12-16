"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { usePlanningRuntime } from "./planning-runtime";

import type { loadPlanningPreferencesAction } from "@/features/planning/actions/planning.action";
import { emojiAlimento } from "@/features/planning/model/food-display";

type PreferencesSnapshot = Extract<
  Awaited<ReturnType<typeof loadPlanningPreferencesAction>>,
  { ok: true }
>["data"];
type PreferenceTool = "evitar_alimento" | "preferir_menos";

export function usePlanningPreferences(
  sessionId: string | null | undefined,
  refresh: () => Promise<void>,
) {
  const { applyPlanningPreferenceAction, loadPlanningPreferencesAction } =
    usePlanningRuntime().actions;
  const [open, setOpenState] = useState(false);
  const [loadedSnapshot, setSnapshot] = useState<PreferencesSnapshot | null>(null);
  const snapshot = loadedSnapshot?.sessao.sessao_id === sessionId ? loadedSnapshot : null;
  const [term, setTerm] = useState("");
  const [tool, setTool] = useState<PreferenceTool>("evitar_alimento");
  const [pending, setPending] = useState<{
    termo: string;
    ferramenta: PreferenceTool;
    versao: number;
    sessaoId: string;
  } | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const mutationLock = useRef(false);
  const reviewRef = useRef<HTMLElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const titleRef = useRef<HTMLHeadingElement>(null);
  const wasReviewing = useRef(false);
  const requestId = useRef(0);
  const attachReview = useCallback((element: HTMLElement | null) => {
    reviewRef.current = element;
  }, []);
  const attachInput = useCallback((element: HTMLInputElement | null) => {
    inputRef.current = element;
  }, []);
  const attachTitle = useCallback((element: HTMLHeadingElement | null) => {
    titleRef.current = element;
  }, []);

  useEffect(() => {
    if (pending) reviewRef.current?.focus();
    else if (wasReviewing.current) (inputRef.current ?? titleRef.current)?.focus();
    wasReviewing.current = !!pending;
  }, [pending]);

  async function load() {
    setPending(null);
    setSnapshot(null);
    if (!sessionId) return;
    const current = ++requestId.current;
    setBusy(true);
    setError("");
    try {
      const result = await loadPlanningPreferencesAction(sessionId);
      if (current !== requestId.current) return;
      if (result.ok) setSnapshot(result.data);
      else
        setError(
          result.code === "not_found"
            ? "A sessão de planejamento expirou ou não está disponível. Prepare um dia para continuar."
            : result.message,
        );
    } catch {
      setError("Não foi possível consultar as preferências. Tente carregar novamente.");
    } finally {
      if (current === requestId.current) setBusy(false);
    }
  }

  async function setOpen(next: boolean) {
    if (busy) return;
    setOpenState(next);
    setPending(null);
    setTerm("");
    setNotice("");
    if (next) await load();
    else ++requestId.current;
  }

  function review() {
    const normalized = term.trim();
    if (!snapshot || !sessionId || busy) return;
    if (!/^[\p{L}][\p{L}\s-]{1,39}$/u.test(normalized)) {
      setError("Informe um alimento com 2 a 40 letras, espaços ou hífens.");
      return;
    }
    setError("");
    setPending({
      termo: normalized,
      ferramenta: tool,
      versao: snapshot.sessao.versao,
      sessaoId: sessionId,
    });
  }

  async function confirm() {
    if (!pending || !snapshot || busy || mutationLock.current || pending.sessaoId !== sessionId)
      return;
    mutationLock.current = true;
    setBusy(true);
    setError("");
    setNotice("");
    const reviewed = pending;
    setPending(null);
    setSnapshot(null);
    try {
      const result = await applyPlanningPreferenceAction(reviewed);
      if (result.ok) {
        setTerm("");
        setNotice(
          "Preferência salva. Os dias anteriores precisam ser regenerados explicitamente para refletir a mudança.",
        );
        await refresh();
        await load();
      } else {
        if (result.code === "conflict") {
          await refresh();
          await load();
        }
        setError(
          result.code === "conflict"
            ? "Os dados mudaram. Confira as preferências atuais e faça uma nova revisão antes de aplicar."
            : result.message,
        );
      }
    } catch {
      setError(
        "Não foi possível confirmar o resultado. Recarregue as preferências antes de fazer uma nova revisão.",
      );
      await refresh();
    } finally {
      mutationLock.current = false;
      setBusy(false);
    }
  }

  const vetoTiles =
    snapshot?.preferencias.evitar.map((entry) => ({
      ...entry,
      emoji: emojiAlimento(entry.termo),
      originLabel:
        entry.origem === "guardiao"
          ? "Restrição obrigatória do Guardião"
          : "Preferência pessoal: veto",
    })) ?? [];

  return {
    vetoTiles,
    open,
    setOpen,
    snapshot,
    term,
    setTerm,
    tool,
    setTool,
    pending,
    busy,
    error,
    notice,
    review,
    confirm,
    attachReview,
    attachInput,
    attachTitle,
    cancelReview: () => setPending(null),
    reload: load,
    macroRows: snapshot
      ? (["carboidrato", "proteina", "gordura"] as const).map((macro) => ({
          label: { carboidrato: "Carboidratos", proteina: "Proteínas", gordura: "Gorduras" }[macro],
          target: `${snapshot.metas.metas_pct[macro]}%`,
          range: snapshot.metas.faixas_pct[macro].map((percent) => `${percent}%`).join(" a "),
        }))
      : [],
  };
}

export type PlanningPreferencesViewModel = ReturnType<typeof usePlanningPreferences>;
