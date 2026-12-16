import { act, cleanup, render, renderHook, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import * as actions from "@/features/planning/actions/planning.action";
import { PlanningWorkspace } from "@/features/planning/components/pages/planning-workspace";
import { emptyCadastroForm } from "@/features/planning/model/guardian-preview";
import type {
  PerfilPlanejador,
  PlanejamentoDiario,
  RefeicaoChave,
  RefeicaoPlanejada,
} from "@/features/planning/model/planning.types";
import { usePlanningWorkspace } from "@/features/planning/view-models/use-planning-workspace";

vi.mock("@/features/planning/actions/planning.action", () => ({
  loadPlanningWorkspaceAction: vi.fn(),
  saveProfileAction: vi.fn(),
  generateWeekAction: vi.fn(),
  chooseMealOptionAction: vi.fn(),
  loadSubstitutesAction: vi.fn(),
  swapIngredientAction: vi.fn(),
  deleteDayAction: vi.fn(),
}));

function makeMeal(label: string, food: string): RefeicaoPlanejada {
  return {
    refeicao: label,
    metas: { energia_kcal: 550, proteina_g: 25, fibra_g: 8, sodio_mg_max: 600 },
    avaliacao: {},
    sem_opcoes_seguras: false,
    opcoes: [
      {
        itens: [
          {
            grupo: "Proteína",
            codigo: "C0001A",
            alimento: food,
            gramas: 120,
            porcao_tipica_g: 100,
            subtipo: "ave",
            novidade: false,
          },
        ],
        totais: {
          energia_kcal: 540,
          proteina_g: 28,
          carboidrato_g: 60,
          gordura_g: 15,
          fibra_g: 9,
          sodio_mg: 380,
        },
        percentual_da_meta: { energia: 98, proteina: 112, fibra: 112, sodio_do_limite: 63 },
        bem_estar: 0.92,
        nota: 0.89,
        novidade: false,
      },
      {
        itens: [
          {
            grupo: "Proteína",
            codigo: "C0002B",
            alimento: "Omelete simples",
            gramas: 110,
            porcao_tipica_g: 100,
            subtipo: "ovo",
            novidade: false,
          },
        ],
        totais: {
          energia_kcal: 510,
          proteina_g: 24,
          carboidrato_g: 55,
          gordura_g: 17,
          fibra_g: 8,
          sodio_mg: 390,
        },
        percentual_da_meta: { energia: 93, proteina: 96, fibra: 100, sodio_do_limite: 65 },
        bem_estar: 0.88,
        nota: 0.85,
        novidade: false,
      },
    ],
    posicao_escolhida: null,
  };
}

function makeDay(dateIso: string, versao = 1): PlanejamentoDiario {
  const refeicoes: Partial<Record<RefeicaoChave, RefeicaoPlanejada>> = {
    cafe_da_manha: makeMeal("Café da manhã", "Queijo minas"),
    almoco: makeMeal("Almoço", "Frango grelhado"),
    lanche: makeMeal("Lanche", "Iogurte natural"),
    jantar: makeMeal("Jantar", "Peixe assado"),
  };
  return {
    id: `dia-${dateIso}`,
    data: dateIso,
    versao,
    perfil_versao: 1,
    precisa_revalidacao: false,
    regiao: "Sudeste",
    energia_dia_kcal: 2050,
    metodo_energia: "anjos",
    avisos: ["Contaminação cruzada não verificável."],
    avisos_metas: [],
    refeicoes,
    atualizado_em: "2026-12-07T10:00:00Z",
  };
}

const savedProfile: PerfilPlanejador = {
  id: "perfil-1",
  versao: 1,
  restricoes_versao: 1,
  sessao_ativa_id: "sessao-1",
  cadastro: { ...emptyCadastroForm(), nome: "Ana", regiao: "Sudeste", pal: 1.62 },
  nao_misturar: [],
  metodo: "anjos",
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
  entrada: {
    nome: "Ana",
    dados_dri: {
      sexo: "F",
      idade: 30,
      altura_cm: 165,
      peso_kg: 62,
      pal: 1.62,
      metodo: "anjos",
      gestante: false,
      amamentando: false,
    },
    regiao: "Sudeste",
    restricoes: [],
    nao_misturar: [],
    nao_gosta: [],
    avisos: [],
  },
  metas: {
    energia_dia_kcal: 2050,
    metodo: "anjos",
    refeicoes: ["cafe_da_manha", "almoco", "lanche", "jantar"],
    avisos_metas: [],
    metas_refeicoes: {},
  },
  atualizado_em: "2026-12-07T10:00:00Z",
};

beforeEach(() => {
  vi.clearAllMocks();
  vi.stubGlobal(
    "ResizeObserver",
    class ResizeObserver {
      observe() {}
      unobserve() {}
      disconnect() {}
    },
  );
});

afterEach(cleanup);

describe("PlanningWorkspace UI", () => {
  it("refuses choices and substitutions on days requiring revalidation", async () => {
    const staleDay = { ...makeDay("2026-12-07"), precisa_revalidacao: true };
    vi.mocked(actions.chooseMealOptionAction).mockResolvedValue({ ok: true, data: staleDay });
    vi.mocked(actions.loadSubstitutesAction).mockResolvedValue({
      ok: false,
      code: "conflict",
      message: "desatualizado",
    });
    const { result } = renderHook(() =>
      usePlanningWorkspace({
        ok: true,
        data: {
          perfilEnvelope: { existe: true, perfil: savedProfile },
          semana: { inicio: "2026-12-07", fim: "2026-12-13", dias: [staleDay] },
        },
      }),
    );
    await act(() => result.current.chooseOption("2026-12-07", "almoco", 0));
    await act(() =>
      result.current.openSubstitutes("2026-12-07", "almoco", 0, "proteina", "Frango"),
    );
    expect(actions.chooseMealOptionAction).not.toHaveBeenCalled();
    expect(actions.loadSubstitutesAction).not.toHaveBeenCalled();
    expect(result.current.error).toMatch(/desatualizado/i);
  });
  it("sends valid clinical declarations to Django before deciding whether to generate", async () => {
    const user = userEvent.setup();
    const weekDays = Array.from({ length: 7 }, (_, idx) =>
      makeDay(`2026-12-${String(7 + idx).padStart(2, "0")}`),
    );
    vi.mocked(actions.saveProfileAction).mockResolvedValue({
      ok: true,
      data: { existe: true, perfil: savedProfile },
    });
    vi.mocked(actions.generateWeekAction).mockResolvedValue({
      ok: true,
      data: { inicio: "2026-12-07", fim: "2026-12-13", dias: weekDays },
    });

    render(
      <PlanningWorkspace
        initialData={{
          ok: true,
          data: {
            perfilEnvelope: { existe: false, perfil: null },
            semana: { inicio: "2026-12-07", fim: "2026-12-13", dias: [] },
          },
        }}
      />,
    );

    const generateBtn = screen.getByRole("button", { name: "Salvar e gerar semana (7 dias)" });
    expect(generateBtn).toBeEnabled();

    await user.click(screen.getByLabelText("Estou gestante"));
    expect(screen.queryByText("Guardião bloqueou a geração.")).not.toBeInTheDocument();
    expect(generateBtn).toBeEnabled();

    await user.click(screen.getByLabelText("Estou gestante"));
    expect(screen.getByText(/Orientações preliminares: salve/)).toBeInTheDocument();
    expect(generateBtn).toBeEnabled();

    await user.type(screen.getByLabelText("Nome"), "Ana");
    await user.click(generateBtn);

    await waitFor(() => expect(actions.saveProfileAction).toHaveBeenCalledTimes(1));
    await waitFor(() => expect(actions.generateWeekAction).toHaveBeenCalledTimes(1));

    expect(await screen.findByRole("heading", { name: "Café da manhã" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Almoço" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Lanche" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Jantar" })).toBeInTheDocument();

    await user.click(screen.getByRole("tab", { name: "Semana" }));
    expect(screen.getAllByRole("button", { name: "Abrir dia" })).toHaveLength(7);
  });

  it("registers meal choice and swaps ingredient via SOM substitutes dialog", async () => {
    const user = userEvent.setup();
    const initialDay = makeDay("2026-12-07", 1);
    const chosenDay: PlanejamentoDiario = {
      ...initialDay,
      versao: 2,
      refeicoes: {
        ...initialDay.refeicoes,
        almoco: { ...initialDay.refeicoes.almoco!, posicao_escolhida: 0 },
      },
    };
    const swappedDay: PlanejamentoDiario = {
      ...chosenDay,
      versao: 3,
      refeicoes: {
        ...chosenDay.refeicoes,
        almoco: makeMeal("Almoço", "Ovo cozido"),
      },
    };

    vi.mocked(actions.chooseMealOptionAction).mockResolvedValue({ ok: true, data: chosenDay });
    vi.mocked(actions.loadSubstitutesAction).mockResolvedValue({
      ok: true,
      data: {
        original: {
          grupo: "proteina",
          codigo: "C0001A",
          alimento: "Frango grelhado",
          gramas: 120,
          porcao_tipica_g: 100,
          subtipo: "ave",
        },
        gaveta_no_mapa: null,
        substitutos: [
          {
            codigo: "C0009Z",
            nome: "Ovo cozido",
            motivo: "Equivalente",
            distancia_no_mapa: 0.1,
            por_100g: { energia_kcal: 146 },
            comum: true,
            gramas: 135,
            bem_estar_depois: 0.94,
          },
        ],
        barrados_pela_trava: 2,
      },
    });
    vi.mocked(actions.swapIngredientAction).mockResolvedValue({ ok: true, data: swappedDay });

    render(
      <PlanningWorkspace
        initialData={{
          ok: true,
          data: {
            perfilEnvelope: { existe: true, perfil: savedProfile },
            semana: { inicio: "2026-12-07", fim: "2026-12-13", dias: [initialDay] },
          },
        }}
      />,
    );

    const chooseButtons = screen.getAllByRole("button", { name: "Escolher opção 1" });
    await user.click(chooseButtons[1]!); // Almoço
    await waitFor(() =>
      expect(actions.chooseMealOptionAction).toHaveBeenCalledWith({
        data: "2026-12-07",
        versao: 1,
        refeicao: "almoco",
        posicao: 0,
      }),
    );

    await user.click(screen.getByRole("button", { name: "Trocar Frango grelhado" }));
    expect(await screen.findByText("Ovo cozido")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Aplicar troca" }));
    await waitFor(() =>
      expect(actions.swapIngredientAction).toHaveBeenCalledWith({
        data: "2026-12-07",
        versao: 2,
        refeicao: "almoco",
        posicao: 0,
        grupo: "proteina",
        codigo_novo: "C0009Z",
      }),
    );
    expect(await screen.findByText("Ovo cozido")).toBeInTheDocument();
  });

  it("disables stale plan mutations, surfaces Sem opções seguras and supports explicit single-day generation and deletion", async () => {
    const user = userEvent.setup();
    const staleDay: PlanejamentoDiario = {
      ...makeDay("2026-12-07", 4),
      precisa_revalidacao: true,
      refeicoes: {
        cafe_da_manha: makeMeal("Café da manhã", "Pão francês"),
        lanche_da_manha: {
          refeicao: "Lanche da manhã",
          metas: { energia_kcal: 200, proteina_g: 8, fibra_g: 3, sodio_mg_max: 240 },
          avaliacao: {},
          sem_opcoes_seguras: true,
          motivo: "Nenhuma combinação vegana segura para esta meta.",
          opcoes: [],
          posicao_escolhida: null,
        },
        almoco: makeMeal("Almoço", "Frango grelhado"),
        lanche_da_tarde: makeMeal("Lanche da tarde", "Banana prata"),
        jantar: makeMeal("Jantar", "Peixe assado"),
      },
    };

    vi.mocked(actions.loadSubstitutesAction).mockResolvedValue({
      ok: true,
      data: {
        original: {
          grupo: "proteina",
          codigo: "C0001A",
          alimento: "Frango grelhado",
          gramas: 120,
          porcao_tipica_g: 100,
          subtipo: "ave",
        },
        gaveta_no_mapa: [1, 2],
        substitutos: [
          {
            codigo: "C0009Z",
            nome: "Tofu grelhado",
            motivo: "Equivalente",
            distancia_no_mapa: 0,
            por_100g: { kcal: 140, nutriscore: "A" },
            comum: true,
            gramas: 130,
            bem_estar_depois: 0.95,
          },
        ],
        barrados_pela_trava: 1,
      },
    });
    vi.mocked(actions.swapIngredientAction).mockResolvedValueOnce({
      ok: false,
      code: "conflict",
      message: "Os dados foram atualizados em outra ação. Recarregue antes de tentar novamente.",
    });
    vi.mocked(actions.deleteDayAction).mockResolvedValueOnce({
      ok: true,
      data: undefined,
    });
    vi.mocked(actions.generateWeekAction).mockResolvedValueOnce({
      ok: true,
      data: {
        inicio: "2026-12-07",
        fim: "2026-12-13",
        dias: [{ ...staleDay, precisa_revalidacao: false, versao: 1 }],
      },
    });

    render(
      <PlanningWorkspace
        initialData={{
          ok: true,
          data: {
            perfilEnvelope: { existe: true, perfil: savedProfile },
            semana: { inicio: "2026-12-07", fim: "2026-12-13", dias: [staleDay] },
          },
        }}
      />,
    );

    expect(
      screen.getByText(/Seu perfil ou restrições mudaram desde a geração desta semana/i),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Nenhuma combinação vegana segura para esta meta."),
    ).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Lanche da manhã" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Lanche da tarde" })).toBeInTheDocument();

    expect(screen.getByRole("button", { name: "Trocar Frango grelhado" })).toBeDisabled();
    expect(actions.loadSubstitutesAction).not.toHaveBeenCalled();

    await user.click(screen.getByRole("button", { name: "Remover dia" }));
    await waitFor(() => expect(actions.deleteDayAction).toHaveBeenCalledWith("2026-12-07", 4));
    expect(await screen.findByText("Nenhum planejamento salvo para este dia")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /Gerar planejamento para/i }));
    await waitFor(() =>
      expect(actions.generateWeekAction).toHaveBeenCalledWith({
        data_inicio: "2026-12-07",
        quantidade_dias: 1,
        politica: "bandit",
      }),
    );
  });

  it("blocks incomplete 4-meal selection in Cadastro form and enables 5-meal schedule", async () => {
    const user = userEvent.setup();
    render(
      <PlanningWorkspace
        initialData={{
          ok: true,
          data: {
            perfilEnvelope: { existe: false, perfil: null },
            semana: { inicio: "2026-12-07", fim: "2026-12-13", dias: [] },
          },
        }}
      />,
    );

    const generateBtn = screen.getByRole("button", { name: "Salvar e gerar semana (7 dias)" });
    expect(generateBtn).toBeEnabled();

    await user.click(screen.getByRole("checkbox", { name: "Lanche da manhã" }));
    expect(
      screen.getByText("Orientações preliminares: revise os campos indicados."),
    ).toBeInTheDocument();
    expect(generateBtn).toBeDisabled();

    await user.click(screen.getByRole("checkbox", { name: "Lanche da tarde" }));
    expect(screen.getByText(/Orientações preliminares: salve/)).toBeInTheDocument();
    expect(generateBtn).toBeEnabled();
  });
});
