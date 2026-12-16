import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, it, vi } from "vitest";

import { PlanningHome } from "@/features/planning/components/pages/planning-home";
import type {
  PlanejamentoDiario,
  PlanningWorkspaceData,
  RefeicaoPlanejada,
} from "@/features/planning/model/planning.types";

vi.mock("@/features/planning/actions/planning.action", () => ({
  loadPlanningWorkspaceAction: vi.fn(),
  generateWeekAction: vi.fn(),
}));

function meal(refeicao: string, alimento: string, grupo: string, kcal: number): RefeicaoPlanejada {
  return {
    refeicao,
    metas: { energia_kcal: kcal, proteina_g: 20, fibra_g: 5, sodio_mg_max: 600 },
    avaliacao: {},
    sem_opcoes_seguras: false,
    posicao_escolhida: null,
    opcoes: [
      {
        itens: [
          {
            grupo,
            codigo: `C-${refeicao}`,
            alimento,
            gramas: 120.4,
            porcao_tipica_g: 100,
            subtipo: "x",
            novidade: false,
          },
        ],
        totais: {
          energia_kcal: kcal,
          proteina_g: 21.5,
          carboidrato_g: 40,
          gordura_g: 9,
          fibra_g: 4,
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

const today: PlanejamentoDiario = {
  id: "d1",
  data: "2026-12-10",
  versao: 1,
  perfil_versao: 1,
  precisa_revalidacao: false,
  regiao: "Sudeste",
  energia_dia_kcal: 2000,
  metodo_energia: "anjos",
  avisos: [],
  avisos_metas: [],
  refeicoes: {
    cafe_da_manha: meal("Café da manhã", "Pão, trigo, leite, industrializado", "carboidrato", 500),
    almoco: meal("Almoço", "Carne, porco, pernil, frita (c/ óleo de soja)", "proteina", 900),
    jantar: meal("Jantar", "Ovo, galinha, inteiro, frito", "proteina", 600),
  },
  atualizado_em: null,
};

const data: PlanningWorkspaceData = {
  perfilEnvelope: { existe: false, perfil: null },
  semana: { inicio: "2026-12-07", fim: "2026-12-13", dias: [today] },
};

beforeEach(() => {
  vi.resetAllMocks();
  Element.prototype.scrollIntoView = vi.fn();
});
afterEach(cleanup);

it("leads with today's plate and expands a meal on click", async () => {
  const user = userEvent.setup();
  render(<PlanningHome initialData={{ ok: true, data }} username="Ana" today="2026-12-10" />);

  const overview = screen.getByRole("region", { name: "Hoje no seu prato" });
  expect(screen.queryByText(/kcal|calorias/i)).not.toBeInTheDocument();
  expect(screen.queryByRole("meter")).not.toBeInTheDocument();
  const lunch = within(overview).getByRole("button", { name: /Almoço/ });
  expect(lunch).toHaveAttribute("aria-expanded", "false");
  expect(within(overview).getByText("Carne de porco")).toBeVisible();

  await user.click(lunch);
  expect(lunch).toHaveAttribute("aria-expanded", "true");
  expect(within(overview).queryByText("120 g")).not.toBeInTheDocument();
  expect(within(overview).queryByText("21.5 g")).not.toBeInTheDocument();
  expect(within(overview).getByText("Carne, porco, pernil, frita (c/ óleo de soja)")).toBeVisible();
  expect(screen.queryByText(/kcal|calorias/i)).not.toBeInTheDocument();
});

it("filters the week by meal and opens that meal from a day cell", async () => {
  const user = userEvent.setup();
  render(<PlanningHome initialData={{ ok: true, data }} username="Ana" today="2026-12-10" />);

  await user.click(screen.getByRole("button", { name: "Jantar" }));
  expect(screen.getByRole("rowheader", { name: "Jantar" })).toBeVisible();
  expect(screen.queryByRole("rowheader", { name: "Almoço" })).not.toBeInTheDocument();

  const week = screen.getByRole("region", { name: "Planejamento semanal" });
  await user.click(
    within(week).getByRole("button", { name: /^Jantar, quinta-feira, 10 de dezembro/ }),
  );
  const overview = screen.getByRole("region", { name: "Hoje no seu prato" });
  expect(within(overview).getByRole("button", { name: /Jantar/ })).toHaveAttribute(
    "aria-expanded",
    "true",
  );
});

it("filters mobile day cards and opens meal details", async () => {
  const user = userEvent.setup();
  render(<PlanningHome initialData={{ ok: true, data }} username="Ana" today="2026-12-10" />);
  await user.click(screen.getByRole("button", { name: "Jantar" }));
  const mobileWeek = screen.getByRole("group", { name: "Semana por dia" });
  expect(mobileWeek.querySelectorAll("details")).toHaveLength(7);
  await user.click(
    within(mobileWeek).getByRole("button", { name: /^Jantar, quinta-feira, 10 de dezembro/ }),
  );
  const overview = screen.getByRole("region", { name: "Hoje no seu prato" });
  expect(within(overview).getByRole("button", { name: /Jantar/ })).toHaveAttribute(
    "aria-expanded",
    "true",
  );
});
