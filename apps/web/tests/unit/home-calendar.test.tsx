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
        entrada: {
          dados_dri: {
            sexo: "F",
            idade: 30,
            altura_cm: 165,
            peso_kg: 62,
            metodo: "anjos",
            gestante: false,
            amamentando: false,
          },
          regiao: "Brasil",
          restricoes: [],
          nao_misturar: [],
          nao_gosta: [],
          avisos: [],
        },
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

it("resolves meal rows dynamically for 5-meal schedules and 3-meal profiles", () => {
  const fiveMealDay = {
    id: "day-5",
    data: "2026-12-30",
    versao: 1,
    perfil_versao: 1,
    precisa_revalidacao: false,
    regiao: "Sudeste" as const,
    energia_dia_kcal: 2100,
    metodo_energia: "anjos" as const,
    avisos: ["Sem avaliação clínica."],
    avisos_metas: [
      "Numa dieta vegana, a meta de vitamina B12 depende de alimentos fortificados ou de suplemento. Converse com um nutricionista.",
    ],
    refeicoes: {
      cafe_da_manha: {
        refeicao: "Café da manhã",
        metas: { energia_kcal: 400, proteina_g: 15, fibra_g: 6, sodio_mg_max: 400 },
        avaliacao: {},
        sem_opcoes_seguras: false,
        opcoes: [],
        posicao_escolhida: null,
      },
      lanche_da_manha: {
        refeicao: "Lanche da manhã",
        metas: { energia_kcal: 200, proteina_g: 8, fibra_g: 3, sodio_mg_max: 240 },
        avaliacao: {},
        sem_opcoes_seguras: false,
        opcoes: [
          {
            itens: [
              {
                grupo: "Fruta",
                codigo: "C0055A",
                alimento: "Banana prata",
                gramas: 90,
                porcao_tipica_g: 90,
                subtipo: "banana",
                novidade: false,
              },
            ],
            totais: {
              energia_kcal: 195,
              proteina_g: 7.5,
              carboidrato_g: 32,
              gordura_g: 3.1,
              fibra_g: 3.4,
              sodio_mg: 90,
              ferro_mg: 1.2,
              vit_b12_mcg: 0,
            },
            percentual_da_meta: {
              energia: 98,
              proteina: 94,
              fibra: 113,
              sodio_do_limite: 38,
            },
            bem_estar: 0.93,
            nota: 0.9,
            novidade: false,
          },
        ],
        posicao_escolhida: 0,
      },
      almoco: {
        refeicao: "Almoço",
        metas: { energia_kcal: 650, proteina_g: 25, fibra_g: 9, sodio_mg_max: 700 },
        avaliacao: {},
        sem_opcoes_seguras: false,
        opcoes: [],
        posicao_escolhida: null,
      },
      lanche_da_tarde: {
        refeicao: "Lanche da tarde",
        metas: { energia_kcal: 200, proteina_g: 8, fibra_g: 3, sodio_mg_max: 240 },
        avaliacao: {},
        sem_opcoes_seguras: false,
        opcoes: [],
        posicao_escolhida: null,
      },
      jantar: {
        refeicao: "Jantar",
        metas: { energia_kcal: 650, proteina_g: 25, fibra_g: 9, sodio_mg_max: 700 },
        avaliacao: {},
        sem_opcoes_seguras: false,
        opcoes: [],
        posicao_escolhida: null,
      },
    },
    atualizado_em: null,
  };

  const { result } = renderHook(() =>
    useHomeCalendar(
      {
        ok: true,
        data: {
          ...emptyWeek,
          semana: { ...emptyWeek.semana, dias: [fiveMealDay] },
        },
      },
      "2026-12-30",
    ),
  );

  expect(result.current.meals.map((m) => m.key)).toEqual([
    "cafe_da_manha",
    "lanche_da_manha",
    "almoco",
    "lanche_da_tarde",
    "jantar",
  ]);
  expect(result.current.details.find((d) => d.key === "lanche_da_manha")?.title).toBe(
    "Banana prata",
  );
  expect(result.current.warnings).toHaveLength(2);
});
