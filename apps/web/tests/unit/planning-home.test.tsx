import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, it, vi } from "vitest";

import { loadPlanningWorkspaceAction } from "@/features/planning/actions/planning.action";
import { PlanningHome } from "@/features/planning/components/pages/planning-home";
import type { PlanningWorkspaceData } from "@/features/planning/model/planning.types";

vi.mock("@/features/planning/actions/planning.action", () => ({
  loadPlanningWorkspaceAction: vi.fn(),
  generateWeekAction: vi.fn(),
}));

const data: PlanningWorkspaceData = {
  perfilEnvelope: { existe: false, perfil: null },
  semana: { inicio: "2026-12-07", fim: "2026-12-13", dias: [] },
};

beforeEach(() => vi.resetAllMocks());
afterEach(cleanup);

it("greets the account name and offers generation through the food profile when empty", () => {
  render(<PlanningHome initialData={{ ok: true, data }} username="Ana Maria" today="2026-12-07" />);
  expect(screen.getByRole("heading", { name: "Olá, Ana Maria!" })).toBeVisible();
  expect(screen.getByRole("link", { name: "Gerar meu planejamento" })).toHaveAttribute(
    "href",
    "/formulario",
  );
  expect(screen.getByRole("region", { name: "Planejamento semanal" })).toBeVisible();
  expect(screen.getByRole("button", { name: "Ver domingo, 13 de dezembro" })).toBeVisible();
});

it("shows a neutral greeting and lets the user recover from a failed initial load", async () => {
  vi.mocked(loadPlanningWorkspaceAction).mockResolvedValue({ ok: true, data });
  const user = userEvent.setup();
  render(
    <PlanningHome
      initialData={{ ok: false, message: "API indisponível." }}
      username={null}
      today="2026-12-07"
    />,
  );
  expect(screen.getByRole("heading", { name: "Olá! Que bom ter você por aqui." })).toBeVisible();
  expect(screen.getByRole("alert")).toHaveTextContent("API indisponível.");
  expect(screen.queryByRole("link", { name: "Gerar meu planejamento" })).not.toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: "Tentar novamente" }));
  expect(await screen.findByRole("link", { name: "Gerar meu planejamento" })).toBeVisible();
});

it("returns keyboard focus to the date chooser after selecting a day", async () => {
  const user = userEvent.setup();
  render(<PlanningHome initialData={{ ok: true, data }} username="Ana" today="2026-12-07" />);
  const chooser = screen.getByRole("button", { name: "Escolher outra data" });
  expect(chooser).toHaveAttribute("aria-expanded", "false");
  await user.click(chooser);
  expect(chooser).toHaveAttribute("aria-expanded", "true");
  const date = screen.getByRole("button", { name: "quarta-feira, 9 de dezembro de 2026" });
  date.focus();
  await user.keyboard("{Enter}");
  expect(chooser).toHaveFocus();
  expect(chooser).toHaveAttribute("aria-expanded", "false");
  expect(screen.getByRole("button", { name: "Ver quarta-feira, 9 de dezembro" })).toHaveAttribute(
    "aria-pressed",
    "true",
  );
});
