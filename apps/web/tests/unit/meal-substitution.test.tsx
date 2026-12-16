import { act, renderHook } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";

import {
  loadSubstitutesAction,
  swapIngredientAction,
} from "@/features/planning/actions/planning.action";
import type {
  PlanejamentoDiario,
  ResultadoSubstitutos,
} from "@/features/planning/model/planning.types";
import { useMealSubstitution } from "@/features/planning/view-models/use-meal-substitution";

vi.mock("@/features/planning/actions/planning.action", () => ({
  loadSubstitutesAction: vi.fn(),
  swapIngredientAction: vi.fn(),
}));
beforeEach(() => vi.resetAllMocks());

const day: PlanejamentoDiario = {
  id: "day",
  data: "2026-12-16",
  versao: 7,
  perfil_versao: 1,
  precisa_revalidacao: false,
  regiao: "Brasil",
  energia_dia_kcal: 2000,
  metodo_energia: "anjos",
  avisos: [],
  avisos_metas: [],
  refeicoes: {},
  atualizado_em: null,
};
const suggestions: ResultadoSubstitutos = {
  original: {
    grupo: "proteina",
    codigo: "old",
    alimento: "Carne",
    gramas: 100,
    porcao_tipica_g: 100,
    subtipo: "carne",
  },
  gaveta_no_mapa: null,
  barrados_pela_trava: 0,
  substitutos: [
    {
      codigo: "new",
      nome: "Frango",
      motivo: "Semelhança nutricional",
      distancia_no_mapa: 0.1,
      por_100g: {},
      comum: true,
      gramas: 110,
      bem_estar_depois: 0.9,
    },
  ],
};
it("loads SOM suggestions without saving, then saves the chosen food with the reviewed day version", async () => {
  vi.mocked(loadSubstitutesAction).mockResolvedValue({ ok: true, data: suggestions });
  vi.mocked(swapIngredientAction).mockResolvedValue({ ok: true, data: { ...day, versao: 8 } });
  const onSaved = vi.fn();
  const { result } = renderHook(() =>
    useMealSubstitution({ canUseDay: true, onSaved, onConflict: vi.fn() }),
  );
  await act(() => result.current.open(day, "almoco", 1, "proteina", "Carne"));
  expect(result.current.state?.resultado?.substitutos[0]?.nome).toBe("Frango");
  expect(swapIngredientAction).not.toHaveBeenCalled();
  await act(() => result.current.confirm("new"));
  expect(swapIngredientAction).toHaveBeenCalledWith({
    data: day.data,
    versao: 7,
    refeicao: "almoco",
    posicao: 1,
    grupo: "proteina",
    codigo_novo: "new",
  });
  expect(onSaved).toHaveBeenCalledWith({ ...day, versao: 8 });
  expect(result.current.state).toBeNull();
});

it("requests more candidates and shows unseen alternatives without saving", async () => {
  vi.mocked(loadSubstitutesAction)
    .mockResolvedValueOnce({ ok: true, data: suggestions })
    .mockResolvedValueOnce({
      ok: true,
      data: {
        ...suggestions,
        substitutos: [
          ...suggestions.substitutos,
          { ...suggestions.substitutos[0]!, codigo: "other", nome: "Peixe" },
        ],
      },
    });
  const onSaved = vi.fn();
  const { result } = renderHook(() =>
    useMealSubstitution({ canUseDay: true, onSaved, onConflict: vi.fn() }),
  );
  await act(() => result.current.open(day, "almoco", 0, "proteina", "Carne"));
  await act(() => result.current.regenerate());
  expect(result.current.state?.resultado?.substitutos.map((item) => item.nome)).toEqual(["Peixe"]);
  expect(onSaved).not.toHaveBeenCalled();
});

it("cancels a pending lookup and ignores its late response", async () => {
  let resolve!: (value: Awaited<ReturnType<typeof loadSubstitutesAction>>) => void;
  vi.mocked(loadSubstitutesAction).mockReturnValueOnce(
    new Promise((done) => {
      resolve = done;
    }),
  );
  const onSaved = vi.fn();
  const { result } = renderHook(() =>
    useMealSubstitution({ canUseDay: true, onSaved, onConflict: vi.fn() }),
  );
  let pending!: Promise<void>;
  act(() => {
    pending = result.current.open(day, "almoco", 0, "proteina", "Carne");
  });
  act(() => result.current.close());
  await act(async () => {
    resolve({ ok: true, data: suggestions });
    await pending;
  });
  expect(result.current.state).toBeNull();
  expect(onSaved).not.toHaveBeenCalled();
});

it("discards the review and reloads on conflict without retrying the mutation", async () => {
  vi.mocked(loadSubstitutesAction).mockResolvedValueOnce({ ok: true, data: suggestions });
  vi.mocked(swapIngredientAction).mockResolvedValueOnce({
    ok: false,
    code: "conflict",
    message: "Atualizado em outra aba",
  });
  const onSaved = vi.fn();
  const onConflict = vi.fn();
  const { result } = renderHook(() =>
    useMealSubstitution({ canUseDay: true, onSaved, onConflict }),
  );
  await act(() => result.current.open(day, "almoco", 0, "proteina", "Carne"));
  await act(() => result.current.confirm("new"));
  expect(result.current.state).toBeNull();
  expect(onSaved).not.toHaveBeenCalled();
  expect(onConflict).toHaveBeenCalledOnce();
});

it("refuses substitutions on stale days and without an eligible profile", async () => {
  vi.mocked(loadSubstitutesAction).mockClear();
  const { result, rerender } = renderHook(
    ({ allowed }) =>
      useMealSubstitution({ canUseDay: allowed, onSaved: vi.fn(), onConflict: vi.fn() }),
    { initialProps: { allowed: true } },
  );
  await act(() =>
    result.current.open({ ...day, precisa_revalidacao: true }, "almoco", 0, "proteina", "Carne"),
  );
  rerender({ allowed: false });
  await act(() => result.current.open(day, "almoco", 0, "proteina", "Carne"));
  expect(loadSubstitutesAction).not.toHaveBeenCalled();
});

it("reports connection failures and allows retry without changing the saved meal", async () => {
  vi.mocked(loadSubstitutesAction)
    .mockRejectedValueOnce(new Error("offline"))
    .mockResolvedValueOnce({ ok: true, data: suggestions });
  const onSaved = vi.fn();
  const { result } = renderHook(() =>
    useMealSubstitution({ canUseDay: true, onSaved, onConflict: vi.fn() }),
  );
  await act(() => result.current.open(day, "almoco", 0, "proteina", "Carne"));
  expect(result.current.state?.error).toMatch(/consultar alternativas/);
  await act(() => result.current.regenerate());
  expect(result.current.state?.resultado?.substitutos[0]?.nome).toBe("Frango");
  expect(onSaved).not.toHaveBeenCalled();
});
