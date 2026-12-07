import { afterEach, expect, it, vi } from "vitest";

vi.mock("server-only", () => ({}));
vi.mock("next/headers", () => ({
  cookies: async () => ({ get: () => ({ value: "e30.eyJ1c2VyX2lkIjoxfQ.test" }) }),
}));

import { loadAccountName } from "@/server/planning-loader";

afterEach(() => vi.unstubAllGlobals());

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
