import { afterEach, expect, it, vi } from "vitest";

vi.mock("server-only", () => ({}));
const sessionJar = vi.hoisted(() => ({
  access: "e30.eyJ1c2VyX2lkIjoxfQ.test" as string | undefined,
}));
vi.mock("next/headers", () => ({
  cookies: async () => ({
    get: (name: string) =>
      name === "ratatouille_access" && sessionJar.access ? { value: sessionJar.access } : undefined,
  }),
}));

import { loadAccountName, loadInitialPlanningWorkspace } from "@/server/planning-loader";

afterEach(() => {
  sessionJar.access = "e30.eyJ1c2VyX2lkIjoxfQ.test";
  vi.unstubAllGlobals();
});

it.each([
  [{ username: "ana", nome: " Ana Maria " }, "Ana Maria"],
  [{ username: "ana", nome: "" }, "ana"],
  [{ username: "ana" }, "ana"],
  [{ username: "ana", nome: null }, "ana"],
])("uses the stored name with a username fallback: %j", async (account, expected) => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(JSON.stringify(account))));
  expect(await loadAccountName()).toBe(expected);
});

it("returns a neutral greeting value when the account API is unavailable", async () => {
  vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("offline")));
  expect(await loadAccountName()).toBeNull();
});

it("loads initial planning workspace when authenticated and maps expired or offline sessions cleanly", async () => {
  sessionJar.access = undefined;
  expect(await loadInitialPlanningWorkspace("2026-12-07")).toEqual({
    ok: false,
    message: "Sua sessão expirou. Entre novamente.",
  });

  sessionJar.access = "e30.eyJ1c2VyX2lkIjoxfQ.test";
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => Response.json({ code: "not_authenticated" }, { status: 401 })),
  );
  expect(await loadInitialPlanningWorkspace("2026-12-07")).toEqual({
    ok: false,
    message: "Sua sessão expirou. Entre novamente.",
  });

  vi.stubGlobal(
    "fetch",
    vi.fn(async () => Response.json({ code: "service_unavailable" }, { status: 503 })),
  );
  expect(await loadInitialPlanningWorkspace("2026-12-07")).toEqual({
    ok: false,
    message: "Não foi possível carregar seu planejamento na API. Tente novamente.",
  });

  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: URL) => {
      if (url.pathname === "/api/planejador/perfil/") {
        return Response.json({ existe: false, perfil: null });
      }
      return Response.json({ dias: [] });
    }),
  );
  const loaded = await loadInitialPlanningWorkspace("2026-12-09");
  expect(loaded).toEqual({
    ok: true,
    data: {
      perfilEnvelope: { existe: false, perfil: null },
      semana: { inicio: "2026-12-07", fim: "2026-12-13", dias: [] },
    },
  });
});
