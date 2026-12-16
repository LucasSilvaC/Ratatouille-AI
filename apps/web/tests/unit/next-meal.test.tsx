import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { PlanningHome } from "@/features/planning/components/pages/planning-home";
import { emptyCadastroForm } from "@/features/planning/model/guardian-preview";
import {
  addDaysIso,
  allCalendarMeals,
  pickNextMeal,
  waitLabel,
} from "@/features/planning/model/home-calendar";
import type {
  PerfilPlanejador,
  PlanejamentoDiario,
  RefeicaoPlanejada,
} from "@/features/planning/model/planning.types";

vi.mock("@/features/planning/actions/planning.action", () => ({
  loadPlanningWorkspaceAction: vi.fn(),
  generateWeekAction: vi.fn(),
}));

function meal(refeicao: string, alimento: string): RefeicaoPlanejada {
  return {
    refeicao,
    metas: { energia_kcal: 600, proteina_g: 20, fibra_g: 5, sodio_mg_max: 600 },
    avaliacao: {},
    sem_opcoes_seguras: false,
    posicao_escolhida: null,
    opcoes: [
      {
        itens: [
          {
            grupo: "proteina",
            codigo: refeicao,
            alimento,
            gramas: 100,
            porcao_tipica_g: 100,
            subtipo: "x",
            novidade: false,
          },
        ],
        totais: {
          energia_kcal: 612,
          proteina_g: 20,
          carboidrato_g: 50,
          gordura_g: 10,
          fibra_g: 5,
          sodio_mg: 300,
        },
        percentual_da_meta: { energia: 100, proteina: 100, fibra: 100, sodio_do_limite: 50 },
        bem_estar: 0.9,
        nota: 0.9,
        novidade: false,
      },
    ],
  };
}

function day(data: string): PlanejamentoDiario {
  return {
    id: data,
    data,
    versao: 1,
    perfil_versao: 1,
    precisa_revalidacao: false,
    regiao: "Sudeste",
    energia_dia_kcal: 2000,
    metodo_energia: "anjos",
    avisos: [],
    avisos_metas: [],
    refeicoes: {
      cafe_da_manha: meal("Café da manhã", "Pão, trigo, leite"),
      almoco: meal("Almoço", "Carne, porco, pernil, frita"),
      jantar: meal("Jantar", "Ovo, galinha, inteiro, frito"),
    },
    atualizado_em: null,
  };
}

const slots = allCalendarMeals.filter((slot) =>
  ["cafe_da_manha", "almoco", "jantar"].includes(slot.key),
);

describe("pickNextMeal", () => {
  const today = day("2026-12-10");
  const tomorrow = day("2026-12-11");

  it("picks the next meal of the day and how long until it", () => {
    const pick = pickNextMeal(slots, today, tomorrow, 10 * 60 + 40)!;
    expect(pick.slot.key).toBe("almoco");
    expect(waitLabel(pick)).toBe("Em 1h20");
  });

  it("keeps a meal as current during its first hour", () => {
    const pick = pickNextMeal(slots, today, tomorrow, 12 * 60 + 30)!;
    expect(pick.when).toBe("agora");
    expect(waitLabel(pick)).toBe("Agora");
  });

  it("moves to tomorrow's breakfast after dinner, or nothing without a plan", () => {
    const pick = pickNextMeal(slots, today, tomorrow, 22 * 60)!;
    expect(pick.dateIso).toBe("2026-12-11");
    expect(waitLabel(pick)).toBe("Amanhã às 7h");
    expect(pickNextMeal(slots, today, undefined, 22 * 60)).toBeNull();
  });

  it("adds days across month boundaries", () => {
    expect(addDaysIso("2026-12-31", 1)).toBe("2027-01-01");
  });
});

describe("home hero", () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date(2026, 11, 10, 10, 40));
  });
  afterEach(() => {
    vi.useRealTimers();
    cleanup();
  });

  it("greets with the profile's preferred name and shows the next meal", () => {
    const perfil = {
      cadastro: { ...emptyCadastroForm(), nome: "Ana" },
      avaliacao: { status: "ATENDE" },
      metas: null,
      entrada: null,
    } as unknown as PerfilPlanejador;
    render(
      <PlanningHome
        initialData={{
          ok: true,
          data: {
            perfilEnvelope: { existe: true, perfil },
            semana: { inicio: "2026-12-07", fim: "2026-12-13", dias: [day("2026-12-10")] },
          },
        }}
        username="admin"
        today="2026-12-10"
      />,
    );

    expect(screen.getByRole("heading", { level: 1, name: "Olá, Ana!" })).toBeVisible();
    const card = screen.getByRole("region", { name: "Almoço" });
    expect(card).toHaveTextContent("Em 1h20");
    expect(card).toHaveTextContent("Carne de porco");
    expect(card).not.toHaveTextContent(/kcal|calorias/i);
  });

  it("falls back to the account name when the profile has no name", () => {
    render(
      <PlanningHome
        initialData={{
          ok: true,
          data: {
            perfilEnvelope: { existe: false, perfil: null },
            semana: { inicio: "2026-12-07", fim: "2026-12-13", dias: [] },
          },
        }}
        username="admin"
        today="2026-12-10"
      />,
    );
    expect(screen.getByRole("heading", { level: 1, name: "Olá, admin!" })).toBeVisible();
    expect(screen.getByText("Nada planejado por aqui ainda.")).toBeVisible();
  });
});
