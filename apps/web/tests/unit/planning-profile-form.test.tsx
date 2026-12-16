import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import * as actions from "@/features/planning/actions/planning.action";
import { PlanningProfileForm } from "@/features/planning/components/pages/planning-profile-form";
import {
  avaliarCadastroLocal,
  emptyCadastroForm,
} from "@/features/planning/model/guardian-preview";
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
  id: "profile-1",
  versao: 1,
  restricoes_versao: 1,
  sessao_ativa_id: null,
  cadastro: { ...emptyCadastroForm(), nome: "Ana" },
  nao_misturar: [],
  metodo: "anjos",
  avaliacao: {
    status: "ATENDE",
    motivos: [],
    avisos: [],
    pendencias: [],
    bloqueios: [],
    restricoes_fora_schema: [],
    itens: [],
    idade: 30,
    pal_faixa: "Ativo",
  },
  entrada: avaliarCadastroLocal(emptyCadastroForm()).entrada,
  metas: null,
  atualizado_em: null,
} satisfies PerfilPlanejador;

const initialData = {
  ok: true as const,
  data: {
    perfilEnvelope: { existe: false, perfil: null },
    semana: { inicio: "2026-12-07", fim: "2026-12-13", dias: [] },
  },
};

it("does not announce local care verdicts on conditions before the saved analysis", () => {
  render(<PlanningProfileForm initialData={initialData} />);
  expect(screen.queryAllByText(/\(Não atende\)/)).toHaveLength(0);
  expect(screen.queryAllByText(/\(Parcial\)/)).toHaveLength(0);
});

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
  it("shows the saved Django analysis and marks it stale after editing", async () => {
    const user = userEvent.setup();
    vi.mocked(actions.saveProfileAction).mockResolvedValue({
      ok: true,
      data: {
        existe: true,
        perfil: {
          ...savedProfile,
          avaliacao: {
            ...savedProfile.avaliacao,
            status: "BLOQUEIA",
            status_guardiao: "PENDENTE",
            pendencias: ["Alergia necessita análise de segurança."],
            bloqueios: [],
            motivos: ["Aguardando política aprovada."],
            avisos: ["Consulta bibliográfica disponível."],
            guardiao: {
              status_atendimento: "PENDENTE",
              justificativa: {
                resumo: "Aguardando política aprovada.",
                fontes: [
                  {
                    documento: "Referência enviada pelo Django",
                    pagina: 12,
                    trecho: "Trecho da evidência.",
                  },
                ],
              },
              restricoes: [],
              ingredientes_excluidos: [],
              regras_operacionais: [],
              respostas_nutripedia: [],
              orientacoes_seguranca: [],
              alertas: [],
              pendencias: [],
            },
          },
        } as PerfilPlanejador,
      },
    });
    render(<PlanningProfileForm initialData={initialData} />);
    await user.click(screen.getByRole("button", { name: "Salvar perfil" }));
    expect(await screen.findByRole("heading", { name: "Análise do seu perfil" })).toBeVisible();
    expect(screen.getByText("PENDENTE — Aguardando análise de segurança")).toBeVisible();
    expect(screen.getByText("Alergia necessita análise de segurança.")).toBeVisible();
    expect(screen.getByRole("button", { name: "Salvar e gerar semana (7 dias)" })).toBeDisabled();
    await user.click(screen.getByText("Fontes e evidências da análise"));
    expect(screen.getByText("Referência enviada pelo Django — página 12")).toBeVisible();
    expect(screen.getByText("Trecho da evidência.")).toBeVisible();
    await user.click(screen.getByLabelText("Estou gestante"));
    expect(screen.getByText(/análise salva está desatualizada/i)).toBeVisible();
  });

  it("shows only the cadastro, without the weekly menu tabs", () => {
    render(<PlanningProfileForm initialData={initialData} />);

    expect(screen.getByRole("heading", { level: 1, name: "Seu perfil alimentar" })).toBeVisible();
    expect(screen.getByRole("heading", { name: "Restrições" })).toBeVisible();
    expect(screen.queryByRole("tab")).not.toBeInTheDocument();
    expect(screen.queryByText("Cardápio semanal")).not.toBeInTheDocument();
    expect(screen.queryByText("Guardião liberou seu cadastro.")).not.toBeInTheDocument();
    expect(screen.getByText(/orientações preliminares/i)).toBeVisible();
  });

  it("sends valid declarations for server evaluation and opens the week on the home after generating", async () => {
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
    expect(generateBtn).toBeEnabled();
    expect(screen.queryByText("Guardião bloqueou a geração.")).not.toBeInTheDocument();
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
