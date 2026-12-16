import { describe, expect, it } from "vitest";

import {
  createDemoRepository,
  DEMO_STORAGE_KEY,
} from "@/features/planning-demo/model/demo-repository";

function memoryStorage() {
  const entries = new Map<string, string>();
  return {
    getItem: (key: string) => entries.get(key) ?? null,
    setItem: (key: string, content: string) => {
      entries.set(key, content);
    },
    removeItem: (key: string) => {
      entries.delete(key);
    },
  };
}

const generation = { data_inicio: "2026-12-14", quantidade_dias: 7, politica: "bandit" } as const;

describe("documentation demo repository", () => {
  it("reports storage failures without claiming that a week was saved", async () => {
    const storage = memoryStorage();
    storage.setItem = () => {
      throw new Error("Quota exceeded");
    };
    const repository = createDemoRepository(storage);
    expect(await repository.actions.generateWeekAction(generation)).toMatchObject({
      ok: false,
      code: "unavailable",
    });
    expect(repository.load(generation.data_inicio).semana.dias).toEqual([]);
  });
  it("cycles three distinct weeks, persists its position and isolates visitors", async () => {
    const storage = memoryStorage();
    const repository = createDemoRepository(storage);
    const weeks = [];
    for (let count = 0; count < 4; count++) {
      await createDemoRepository(storage).actions.generateWeekAction(generation);
      weeks.push(repository.load(generation.data_inicio).semana.dias.map((day) => day.refeicoes));
    }
    expect(weeks[0]).not.toEqual(weeks[1]);
    expect(weeks[1]).not.toEqual(weeks[2]);
    expect(weeks[3]).toEqual(weeks[0]);
    expect(createDemoRepository(memoryStorage()).load(generation.data_inicio).semana.dias).toEqual(
      [],
    );
  });
  it("recovers from corrupt and incompatible storage and resets only demo state", async () => {
    const storage = memoryStorage();
    storage.setItem("real-session", "preserve");
    const repository = createDemoRepository(storage);
    for (const invalid of [
      "{broken",
      JSON.stringify({ version: 2 }),
      JSON.stringify({
        version: 1,
        cycle: 0,
        days: { "2026-12-14": { template: 10000, version: 1, choices: {} } },
      }),
    ]) {
      storage.setItem(DEMO_STORAGE_KEY, invalid);
      expect(repository.load().perfilEnvelope.perfil?.cadastro.nome).toBe("Lucas");
      expect((await repository.actions.generateWeekAction(generation)).ok).toBe(true);
    }
    repository.reset();
    expect(repository.load(generation.data_inicio).semana.dias).toEqual([]);
    expect(storage.getItem("real-session")).toBe("preserve");
  });
  it("persists meal choices and removes a day without changing the others", async () => {
    const storage = memoryStorage();
    const repository = createDemoRepository(storage);
    await repository.actions.generateWeekAction(generation);
    const day = repository.load(generation.data_inicio).semana.dias[0]!;
    const result = await repository.actions.chooseMealOptionAction({
      data: day.data,
      versao: day.versao,
      refeicao: "almoco",
      posicao: 1,
    });
    expect(result.ok).toBe(true);
    const reloaded = createDemoRepository(storage).load(day.data).semana.dias[0]!;
    expect(reloaded.refeicoes.almoco?.posicao_escolhida).toBe(1);
    expect((await repository.actions.deleteDayAction(day.data, reloaded.versao)).ok).toBe(true);
    expect(repository.load(day.data).semana.dias).toHaveLength(6);
  });
  it("saves edited restrictions locally and prevents using the base cardápios for them", async () => {
    const storage = memoryStorage();
    const repository = createDemoRepository(storage);
    const profile = repository.load().perfilEnvelope.perfil!;
    const saved = await repository.actions.saveProfileAction({
      cadastro: { ...profile.cadastro, alergias: ["leite"] },
      nao_misturar: [],
      metodo: profile.metodo,
    });
    expect(saved.ok).toBe(true);
    expect(createDemoRepository(storage).load().perfilEnvelope.perfil?.cadastro.alergias).toEqual([
      "leite",
    ]);
    expect(repository.load().perfilEnvelope.perfil?.entrada).toBeNull();
    expect((await repository.actions.generateWeekAction(generation)).ok).toBe(false);
  });
  it("generates seven local days and restores them after reloading", async () => {
    const storage = memoryStorage();
    const repository = createDemoRepository(storage);
    expect(repository.load(generation.data_inicio).semana.dias).toHaveLength(0);
    const result = await repository.actions.generateWeekAction(generation);
    expect(result.ok).toBe(true);
    expect(repository.load(generation.data_inicio).semana.dias).toHaveLength(7);
    expect(createDemoRepository(storage).load(generation.data_inicio)).toEqual(
      repository.load(generation.data_inicio),
    );
  });
});
