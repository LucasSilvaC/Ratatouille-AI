import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, expect, it, vi } from "vitest";

import {
  deleteIngredient,
  loadIngredientCatalog,
  updateIngredient,
} from "@/features/ingredients/actions/ingredient.action";
import { IngredientCatalogView } from "@/features/ingredients/components/organisms/ingredient-catalog-view";
import type { IngredientCatalog } from "@/features/ingredients/model/ingredient.types";

vi.mock("@/features/ingredients/actions/ingredient.action", () => ({
  createIngredient: vi.fn(),
  deleteIngredient: vi.fn(),
  loadIngredientCatalog: vi.fn(),
  updateIngredient: vi.fn(),
}));

const rice = { codigo: "BRC001", descricao: "Arroz integral", classe: 3 };
const beans = { codigo: "BRC002", descricao: "Feijão preto", classe: 4 };
const classes = [
  { id: 3, nome: "Cereais" },
  { id: 4, nome: "Leguminosas" },
];

function catalog(items = [rice, beans], canWrite = false): IngredientCatalog {
  return {
    page: {
      items,
      total: items.length,
      pageCount: items.length > 0 ? 1 : 0,
      hasNext: false,
      hasPrevious: false,
    },
    classes,
    canWrite,
  };
}

afterEach(() => {
  cleanup();
  vi.resetAllMocks();
});

it("expands an ingredient in both views while keeping read-only controls hidden", async () => {
  const user = userEvent.setup();
  render(<IngredientCatalogView initialCatalog={{ ok: true, data: catalog() }} />);

  const table = screen.getByRole("table", { name: "Catálogo de ingredientes" });
  const row = within(table).getByRole("button", { name: /Arroz integral/ });
  await user.click(row);
  expect(row).toHaveAttribute("aria-expanded", "true");
  expect(screen.getByText("Descrição completa")).toBeVisible();
  expect(screen.queryByRole("button", { name: "Editar" })).toBeNull();
  expect(screen.queryByRole("button", { name: "Novo ingrediente" })).toBeNull();

  await user.click(screen.getByRole("button", { name: "Cartões" }));
  expect(screen.queryByRole("table")).toBeNull();
  const card = screen.getByRole("button", { name: /Arroz integral/ });
  expect(card).toHaveAttribute("aria-expanded", "true");
  await user.click(card);
  expect(card).toHaveAttribute("aria-expanded", "false");
  expect(screen.queryByText("Descrição completa")).toBeNull();
});

it("applies and clears filters, showing the latest catalog results", async () => {
  const user = userEvent.setup();
  vi.mocked(loadIngredientCatalog)
    .mockResolvedValueOnce({ ok: true, data: catalog([beans]) })
    .mockResolvedValueOnce({ ok: true, data: catalog() });
  render(<IngredientCatalogView initialCatalog={{ ok: true, data: catalog() }} />);

  await user.type(screen.getByRole("searchbox", { name: "Busca" }), "feijão");
  await user.click(screen.getByRole("button", { name: "Buscar" }));
  expect(await screen.findByText("1 ingrediente encontrado")).toBeVisible();
  expect(loadIngredientCatalog).toHaveBeenCalledWith({
    search: "feijão",
    codigo: "",
    classe: "",
    page: 1,
  });

  await user.click(screen.getByRole("button", { name: "Limpar" }));
  expect(await screen.findByText("2 ingredientes encontrados")).toBeVisible();
  expect(screen.getByRole("searchbox", { name: "Busca" })).toHaveValue("");
});

it("lets staff edit an ingredient and recovers from a protected deletion", async () => {
  const user = userEvent.setup();
  const edited = { ...rice, descricao: "Arroz integral cozido" };
  vi.mocked(updateIngredient).mockResolvedValue({ ok: true, data: undefined });
  vi.mocked(loadIngredientCatalog).mockResolvedValue({ ok: true, data: catalog([edited], true) });
  vi.mocked(deleteIngredient).mockResolvedValue({
    ok: false,
    message: "O ingrediente está em uso.",
  });
  render(<IngredientCatalogView initialCatalog={{ ok: true, data: catalog([rice], true) }} />);

  await user.click(screen.getByRole("button", { name: /Arroz integral/ }));
  await user.click(screen.getByRole("button", { name: "Editar" }));
  const editor = screen.getByRole("dialog", { name: "Editar ingrediente" });
  expect(within(editor).getByRole("textbox", { name: "Código" })).toHaveAttribute("readonly");
  const description = within(editor).getByRole("textbox", { name: "Descrição" });
  await user.clear(description);
  await user.type(description, edited.descricao);
  await user.click(within(editor).getByRole("button", { name: "Salvar ingrediente" }));
  expect(await screen.findByText("Ingrediente atualizado.")).toBeVisible();
  expect(updateIngredient).toHaveBeenCalledWith(edited);

  await user.click(screen.getByRole("button", { name: "Excluir" }));
  const deletion = screen.getByRole("dialog", { name: "Excluir ingrediente?" });
  await user.click(within(deletion).getByRole("button", { name: "Excluir ingrediente" }));
  expect(await within(deletion).findByRole("alert")).toHaveTextContent(
    "O ingrediente está em uso.",
  );
  expect(deleteIngredient).toHaveBeenCalledWith(rice.codigo);
  await user.click(within(deletion).getByRole("button", { name: "Cancelar" }));
  expect(screen.queryByRole("dialog")).toBeNull();
});
