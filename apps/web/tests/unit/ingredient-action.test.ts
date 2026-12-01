import { afterEach, expect, it, vi } from "vitest";

import {
  createIngredient,
  deleteIngredient,
  loadIngredientCatalog,
  updateIngredient,
} from "@/features/ingredients/actions/ingredient.action";

vi.mock("server-only", () => ({}));
vi.mock("next/headers", () => ({
  cookies: async () => ({ get: () => ({ value: "test-access" }) }),
}));

afterEach(() => vi.unstubAllGlobals());

it("consults the authenticated Django catalog with the selected filters", async () => {
  const fetchCatalog = vi.fn(async (url: URL, init: RequestInit) => {
    expect(new Headers(init.headers).get("Authorization")).toBe("Bearer test-access");
    if (init.method === "OPTIONS") return Response.json({ actions: { POST: {} } });
    if (url.pathname === "/api/classes/") {
      return Response.json({
        count: 1,
        previous: null,
        next: null,
        results: [{ id: 5, nome: "Frutas" }],
      });
    }
    expect(url.pathname).toBe("/api/alimentos/");
    expect(Object.fromEntries(url.searchParams)).toEqual({
      page: "2",
      search: "maçã",
      codigo: "F/0001",
      classe: "5",
    });
    return Response.json({
      count: 51,
      previous: "/api/alimentos/?page=1",
      next: null,
      results: [{ codigo: "F/0001", descricao: "Maçã", classe: 5 }],
    });
  });
  vi.stubGlobal("fetch", fetchCatalog);

  await expect(
    loadIngredientCatalog({ page: 2, search: "maçã", codigo: "F/0001", classe: "5" }),
  ).resolves.toEqual({
    ok: true,
    data: {
      canWrite: true,
      classes: [{ id: 5, nome: "Frutas" }],
      page: {
        items: [{ codigo: "F/0001", descricao: "Maçã", classe: 5 }],
        total: 51,
        pageCount: 2,
        hasNext: false,
        hasPrevious: true,
      },
    },
  });
});

it("creates, edits and deletes by the exact code, reporting protected deletions", async () => {
  const fetchCatalog = vi.fn(async (url: URL, init: RequestInit) => {
    const description = "Maçã";
    switch (init.method) {
      case "POST":
        expect(url.pathname).toBe("/api/alimentos/");
        expect(JSON.parse(String(init.body))).toEqual({
          codigo: "F/00?#",
          descricao: description,
          classe: 5,
        });
        return Response.json({}, { status: 201 });
      case "PATCH":
        expect(url.pathname).toBe("/api/alimentos/F%2F00%3F%23/");
        expect(JSON.parse(String(init.body))).toEqual({ descricao: "Maçã verde", classe: 5 });
        return Response.json({});
      case "DELETE":
        expect(url.pathname).toBe("/api/alimentos/F%2F00%3F%23/");
        return new Response(null, { status: 409 });
      default:
        throw new Error("Unexpected catalog request");
    }
  });
  vi.stubGlobal("fetch", fetchCatalog);

  const original = { codigo: "F/00?#", descricao: "Maçã", classe: 5 };
  await expect(createIngredient(original)).resolves.toMatchObject({ ok: true });
  await expect(updateIngredient({ ...original, descricao: "Maçã verde" })).resolves.toMatchObject({
    ok: true,
  });
  await expect(deleteIngredient(original.codigo)).resolves.toEqual({
    ok: false,
    message: "Este ingrediente possui vínculos e não pode ser excluído.",
  });
  expect(fetchCatalog).toHaveBeenCalledTimes(3);
});
