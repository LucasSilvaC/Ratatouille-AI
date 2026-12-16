"use client";

import { useRef, useState } from "react";

import type { GrupoAlimento, PlanejamentoDiario, RefeicaoChave } from "../model/planning.types";

import { usePlanningRuntime } from "./planning-runtime";
import type { SubstituteDialogState } from "./use-planning-workspace";

interface Input {
  canUseDay: boolean;
  onSaved: (day: PlanejamentoDiario) => void;
  onConflict: () => Promise<void> | void;
}
interface SwapState extends SubstituteDialogState {
  versao: number;
  saving: boolean;
  seen: string[];
  exhausted: boolean;
}
interface MealSubstitution {
  state: SwapState | null;
  open: (
    day: PlanejamentoDiario,
    meal: RefeicaoChave,
    position: number,
    group: GrupoAlimento,
    label: string,
  ) => Promise<void>;
  close: () => void;
  regenerate: () => Promise<void>;
  confirm: (code: string) => Promise<void>;
}

export function useMealSubstitution({ canUseDay, onSaved, onConflict }: Input): MealSubstitution {
  const { loadSubstitutesAction, swapIngredientAction } = usePlanningRuntime().actions;
  const [state, setState] = useState<SwapState | null>(null);
  const current = useRef<SwapState | null>(null);
  const request = useRef(0);
  function update(next: SwapState | null) {
    current.current = next;
    setState(next);
  }
  async function conflict() {
    update(null);
    await onConflict();
  }
  async function load(target: SwapState, n: number) {
    const id = ++request.current;
    update({ ...target, loading: true, error: "" });
    try {
      const result = await loadSubstitutesAction({
        data: target.data,
        refeicao: target.refeicao,
        posicao: target.posicao,
        grupo: target.grupo,
        n,
      });
      if (id !== request.current) return;
      if (!result.ok) {
        if (result.code === "conflict" || result.code === "not_found") return await conflict();
        update({ ...target, loading: false, error: result.message });
        return;
      }
      const alternatives = result.data.substitutos.filter(
        (item) => !target.seen.includes(item.codigo),
      );
      update({
        ...target,
        loading: false,
        exhausted: n === 20 && alternatives.length === 0,
        resultado: { ...result.data, substitutos: alternatives },
      });
    } catch {
      if (id === request.current)
        update({
          ...target,
          loading: false,
          error: "Não foi possível consultar alternativas. Tente novamente.",
        });
    }
  }
  async function open(
    day: PlanejamentoDiario,
    meal: RefeicaoChave,
    position: number,
    group: GrupoAlimento,
    label: string,
  ) {
    if (!canUseDay || day.precisa_revalidacao || current.current) return;
    await load(
      {
        data: day.data,
        versao: day.versao,
        refeicao: meal,
        posicao: position,
        grupo: group,
        originalLabel: label,
        loading: false,
        saving: false,
        error: "",
        resultado: null,
        seen: [],
        exhausted: false,
      },
      6,
    );
  }
  function close() {
    if (current.current?.saving) return;
    request.current += 1;
    update(null);
  }
  async function confirm(code: string) {
    const target = current.current;
    if (
      !target ||
      target.loading ||
      target.saving ||
      !canUseDay ||
      !target.resultado?.substitutos.some((item) => item.codigo === code)
    )
      return;
    update({ ...target, saving: true, error: "" });
    try {
      const result = await swapIngredientAction({
        data: target.data,
        versao: target.versao,
        refeicao: target.refeicao,
        posicao: target.posicao,
        grupo: target.grupo,
        codigo_novo: code,
      });
      if (!result.ok) {
        if (result.code === "conflict" || result.code === "not_found") return await conflict();
        update({ ...target, saving: false, error: result.message });
        return;
      }
      onSaved(result.data);
      update(null);
    } catch {
      update(null);
      await onConflict();
    }
  }
  async function regenerate() {
    const target = current.current;
    if (!target || target.loading || target.saving || target.exhausted) return;
    const seen = [
      ...new Set([
        ...target.seen,
        ...(target.resultado?.substitutos.map((item) => item.codigo) ?? []),
      ]),
    ];
    await load({ ...target, seen, resultado: null }, 20);
  }
  return { state, open, close, confirm, regenerate };
}
