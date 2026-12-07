import { act, renderHook } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";

import {
  loadPlanningWorkspaceAction,
  generateWeekAction,
} from "@/features/planning/actions/planning.action";
import { emptyCadastroForm } from "@/features/planning/model/guardian-preview";
import type { PlanningWorkspaceData } from "@/features/planning/model/planning.types";
import { useHomeCalendar } from "@/features/planning/view-models/use-home-calendar";

vi.mock("@/features/planning/actions/planning.action", () => ({
  loadPlanningWorkspaceAction: vi.fn(),
  generateWeekAction: vi.fn(),
}));

const emptyWeek: PlanningWorkspaceData = {
  perfilEnvelope: { existe: false, perfil: null },
  semana: { inicio: "2026-12-28", fim: "2027-01-03", dias: [] },
};

beforeEach(() => vi.resetAllMocks());

it("opens the selected day in another week across the year boundary", async () => {
  vi.mocked(loadPlanningWorkspaceAction).mockResolvedValue({
    ok: true,
    data: {
      ...emptyWeek,
      semana: { inicio: "2027-01-04", fim: "2027-01-10", dias: [] },
    },
  });
  const { result } = renderHook(() => useHomeCalendar({ ok: true, data: emptyWeek }, "2026-12-30"));
  await act(() => result.current.selectDate("2027-01-06"));
  expect(result.current.weekStart).toBe("2027-01-04");
  expect(result.current.selectedDate).toBe("2027-01-06");
  expect(result.current.days).toHaveLength(7);
});

it("keeps the displayed week and allows retry after an unexpected connection failure", async () => {
  vi.mocked(loadPlanningWorkspaceAction).mockRejectedValueOnce(new Error("offline"));
  const { result } = renderHook(() => useHomeCalendar({ ok: true, data: emptyWeek }, "2026-12-30"));
  await act(() => result.current.selectDate("2027-01-06"));
  expect(result.current.weekStart).toBe("2026-12-28");
  expect(result.current.busy).toBe(false);
  expect(result.current.error).toMatch(/conexão/i);
  vi.mocked(loadPlanningWorkspaceAction).mockResolvedValueOnce({
    ok: true,
    data: {
      ...emptyWeek,
      semana: { inicio: "2027-01-04", fim: "2027-01-10", dias: [] },
    },
  });
  await act(() => result.current.retry());
  expect(result.current.selectedDate).toBe("2027-01-06");
});

it("does not generate without a saved food profile", async () => {
  const { result } = renderHook(() => useHomeCalendar({ ok: true, data: emptyWeek }, "2026-12-30"));
  await act(() => result.current.generate());
  expect(generateWeekAction).not.toHaveBeenCalled();
  expect(result.current.canGenerate).toBe(false);
});

it("generates an empty week and exposes the saved days", async () => {
  const data: PlanningWorkspaceData = {
    ...emptyWeek,
    perfilEnvelope: {
      existe: true,
      perfil: {
        id: "profile",
        versao: 1,
        restricoes_versao: 1,
        sessao_ativa_id: null,
        cadastro: emptyCadastroForm(),
        nao_misturar: [],
        metodo: "anjos",
        entrada: null,
        metas: null,
        atualizado_em: null,
        avaliacao: {
          status: "ATENDE",
          idade: 30,
          pal_faixa: "Leve",
          pendencias: [],
          bloqueios: [],
          motivos: [],
          avisos: [],
          restricoes_fora_schema: [],
          itens: [],
        },
      },
    },
  };
  const day = {
    id: "saved-day",
    data: "2026-12-28",
    versao: 1,
    perfil_versao: 1,
    precisa_revalidacao: false,
    regiao: "Brasil" as const,
    energia_dia_kcal: 2000,
    metodo_energia: "anjos" as const,
    avisos: [],
    avisos_metas: [],
    refeicoes: {},
    atualizado_em: null,
  };
  vi.mocked(generateWeekAction).mockResolvedValue({
    ok: true,
    data: { ...emptyWeek.semana, dias: [day] },
  });
  const { result } = renderHook(() => useHomeCalendar({ ok: true, data }, "2026-12-30"));
  await act(() => result.current.generate());
  expect(generateWeekAction).toHaveBeenCalledWith({
    data_inicio: "2026-12-28",
    quantidade_dias: 7,
    politica: "bandit",
  });
  expect(result.current.workspace?.semana.dias[0]?.id).toBe("saved-day");
  expect(result.current.busy).toBe(false);
  await act(() => result.current.generate());
  expect(generateWeekAction).toHaveBeenLastCalledWith({
    data_inicio: "2026-12-30",
    quantidade_dias: 1,
    politica: "bandit",
  });
});
