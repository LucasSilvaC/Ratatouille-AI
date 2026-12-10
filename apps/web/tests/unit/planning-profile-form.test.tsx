import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import * as actions from "@/features/planning/actions/planning.action";
import { PlanningProfileForm } from "@/features/planning/components/pages/planning-profile-form";
import { emptyCadastroForm } from "@/features/planning/model/guardian-preview";
import type { PerfilPlanejador } from "@/features/planning/model/planning.types";

const push = vi.fn();

vi.mock("next/navigation", () => ({ useRouter: () => ({ push }) }));

vi.mock("@/features/planning/actions/planning.action", () => ({
  loadPlanningWorkspaceAction: vi.fn(),
  saveProfileAction: vi.fn(),
  generateWeekAction: vi.fn(),
  chooseMealOptionAction: vi.fn(),
  loadSubstitutesAction: vi.fn(),
  swapIngredientAction: vi.fn(),
  deleteDayAction: vi.fn(),
}));

const savedProfile = {
  versao: 1,
  cadastro: { ...emptyCadastroForm(), nome: "Ana" },
  nao_misturar: [],
  metodo: "anjos",
  avaliacao: { status: "ATENDE", motivos: [], avisos: [], idade: 30, pal_faixa: "Ativo" },
  metas: null,
} as unknown as PerfilPlanejador;

const initialData = {
  ok: true as const,
  data: {
    perfilEnvelope: { existe: false, perfil: null },
    semana: { inicio: "2026-12-07", fim: "2026-12-13", dias: [] },
  },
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

describe("PlanningProfileForm", () => {
  it("shows only the cadastro, without the weekly menu tabs", () => {
    render(<PlanningProfileForm initialData={initialData} />);

    expect(screen.getByRole("heading", { level: 1, name: "Seu perfil alimentar" })).toBeVisible();
    expect(screen.getByRole("heading", { name: "Restrições" })).toBeVisible();
    expect(screen.queryByRole("tab")).not.toBeInTheDocument();
    expect(screen.queryByText("Cardápio semanal")).not.toBeInTheDocument();
  });

  it("gates generation on the Guardian and opens the week on the home after generating", async () => {
    const user = userEvent.setup();
    vi.mocked(actions.saveProfileAction).mockResolvedValue({
      ok: true,
      data: { existe: true, perfil: savedProfile },
    });
    vi.mocked(actions.generateWeekAction).mockResolvedValue({
      ok: true,
      data: { inicio: "2026-12-07", fim: "2026-12-13", dias: [] },
    });
    render(<PlanningProfileForm initialData={initialData} />);

    const generateBtn = screen.getByRole("button", { name: "Salvar e gerar semana (7 dias)" });
    await user.click(screen.getByLabelText("Estou gestante"));
    expect(generateBtn).toBeDisabled();
    expect(screen.getByText("Guardião bloqueou a geração.")).toBeInTheDocument();

    await user.click(screen.getByLabelText("Estou gestante"));
    await user.click(generateBtn);

    await waitFor(() => expect(push).toHaveBeenCalledWith("/#semana"));
  });

  it("stays on the form when generation fails", async () => {
    const user = userEvent.setup();
    vi.mocked(actions.saveProfileAction).mockResolvedValue({
      ok: true,
      data: { existe: true, perfil: savedProfile },
    });
    vi.mocked(actions.generateWeekAction).mockResolvedValue({
      ok: false,
      code: "unavailable",
      message: "Falha ao gerar a semana.",
    });
    render(<PlanningProfileForm initialData={initialData} />);

    await user.click(screen.getByRole("button", { name: "Salvar e gerar semana (7 dias)" }));

    expect(await screen.findByText("Falha ao gerar a semana.")).toBeInTheDocument();
    expect(push).not.toHaveBeenCalled();
  });
});
