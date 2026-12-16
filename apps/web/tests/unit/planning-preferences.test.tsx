import { act, renderHook } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";

import * as actions from "@/features/planning/actions/planning.action";
import type { PlanningPreferencesData } from "@/features/planning/model/planning.types";
import { usePlanningPreferences } from "@/features/planning/view-models/use-planning-preferences";

vi.mock("@/features/planning/actions/planning.action", () => ({
  loadPlanningPreferencesAction: vi.fn(),
  applyPlanningPreferenceAction: vi.fn(),
}));

const snapshot: PlanningPreferencesData = {
  sessao: {
    sessao_id: "active-session",
    versao: 9,
    data: "2026-12-20",
    refeicoes: ["almoco"],
    energia_dia_kcal: 2000,
    metodo_energia: "anjos",
    avisos: [],
    avisos_metas: [],
  },
  preferencias: { evitar: [], ver_menos: [], criterios_excluidos: [] },
  metas: {
    origem: "padrao",
    faixas_pct: { carboidrato: [45, 65], gordura: [20, 30], proteina: [10, 35] },
    metas_pct: { carboidrato: 60, gordura: 25, proteina: 15 },
    fichas: [],
  },
};

beforeEach(() => vi.resetAllMocks());

it("requires a visual review and cancelling never writes preferences", async () => {
  vi.mocked(actions.loadPlanningPreferencesAction).mockResolvedValue({
    ok: true,
    data: snapshot,
  } as Awaited<ReturnType<typeof actions.loadPlanningPreferencesAction>>);
  const refresh = vi.fn();
  const { result } = renderHook(() => usePlanningPreferences("active-session", refresh));
  await act(() => result.current.setOpen(true));
  act(() => result.current.setTerm("banana"));
  act(() => result.current.review());
  expect(result.current.pending?.termo).toBe("banana");
  act(() => result.current.cancelReview());
  expect(actions.applyPlanningPreferenceAction).not.toHaveBeenCalled();
  expect(refresh).not.toHaveBeenCalled();
});

it("shows canonical percentages without scaling them again", async () => {
  vi.mocked(actions.loadPlanningPreferencesAction).mockResolvedValue({ ok: true, data: snapshot });
  const { result } = renderHook(() => usePlanningPreferences("active-session", vi.fn()));
  await act(() => result.current.setOpen(true));
  expect(result.current.macroRows[0]?.range).toBe("45% a 65%");
  expect(result.current.macroRows[1]?.range).toBe("10% a 35%");
});

it("applies the reviewed operation using the actual session version and refreshes days", async () => {
  vi.mocked(actions.loadPlanningPreferencesAction).mockResolvedValue({
    ok: true,
    data: snapshot,
  } as Awaited<ReturnType<typeof actions.loadPlanningPreferencesAction>>);
  vi.mocked(actions.applyPlanningPreferenceAction).mockResolvedValue({
    ok: true,
    data: {
      sessao_id: "active-session",
      versao: 10,
      preferencias: snapshot.preferencias,
      pedido: { termo: "banana", nivel: 1 },
    },
  });
  const refresh = vi.fn().mockResolvedValue(undefined);
  const { result } = renderHook(() => usePlanningPreferences("active-session", refresh));
  await act(() => result.current.setOpen(true));
  act(() => {
    result.current.setTerm("banana");
    result.current.setTool("preferir_menos");
  });
  act(() => result.current.review());
  await act(() => result.current.confirm());
  expect(actions.applyPlanningPreferenceAction).toHaveBeenCalledWith({
    sessaoId: "active-session",
    versao: 9,
    ferramenta: "preferir_menos",
    termo: "banana",
  });
  expect(refresh).toHaveBeenCalledOnce();
  expect(result.current.pending).toBeNull();
});

it("discards a conflicting review, reloads and never replays the mutation", async () => {
  vi.mocked(actions.loadPlanningPreferencesAction).mockResolvedValue({ ok: true, data: snapshot });
  vi.mocked(actions.applyPlanningPreferenceAction).mockResolvedValue({
    ok: false,
    code: "conflict",
    message: "Conflito",
  });
  const refresh = vi.fn().mockResolvedValue(undefined);
  const { result } = renderHook(() => usePlanningPreferences("active-session", refresh));
  await act(() => result.current.setOpen(true));
  act(() => result.current.setTerm("banana"));
  act(() => result.current.review());
  await act(() => result.current.confirm());
  await act(() => result.current.confirm());
  expect(actions.applyPlanningPreferenceAction).toHaveBeenCalledOnce();
  expect(refresh).toHaveBeenCalledOnce();
  expect(result.current.error).toMatch(/nova revisão/i);
  expect(result.current.pending).toBeNull();
});

it("cannot review a snapshot belonging to a previous active session", async () => {
  vi.mocked(actions.loadPlanningPreferencesAction).mockResolvedValue({ ok: true, data: snapshot });
  const { result, rerender } = renderHook(({ id }) => usePlanningPreferences(id, vi.fn()), {
    initialProps: { id: "active-session" },
  });
  await act(() => result.current.setOpen(true));
  act(() => result.current.setTerm("banana"));
  rerender({ id: "new-active-session" });
  act(() => result.current.review());
  await act(() => result.current.confirm());
  expect(result.current.snapshot).toBeNull();
  expect(result.current.pending).toBeNull();
  expect(actions.applyPlanningPreferenceAction).not.toHaveBeenCalled();
});

it("offers preparation without creating an independent session when none is active", async () => {
  const { result } = renderHook(() => usePlanningPreferences(null, vi.fn()));
  await act(() => result.current.setOpen(true));
  expect(result.current.open).toBe(true);
  expect(result.current.snapshot).toBeNull();
  expect(actions.loadPlanningPreferencesAction).not.toHaveBeenCalled();
  expect(actions.applyPlanningPreferenceAction).not.toHaveBeenCalled();
});

it("invalidates review when the planning session expires", async () => {
  vi.mocked(actions.loadPlanningPreferencesAction).mockResolvedValue({
    ok: false,
    code: "not_found",
    message: "404",
  });
  const { result } = renderHook(() => usePlanningPreferences("expired", vi.fn()));
  await act(() => result.current.setOpen(true));
  act(() => result.current.setTerm("banana"));
  act(() => result.current.review());
  expect(result.current.error).toMatch(/sessão.*expirou/i);
  expect(result.current.pending).toBeNull();
  expect(actions.applyPlanningPreferenceAction).not.toHaveBeenCalled();
});
