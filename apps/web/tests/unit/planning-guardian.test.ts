import { describe, expect, it } from "vitest";

import { faixaPal } from "@/features/planning/model/catalog";
import {
  avaliarCadastroLocal,
  emptyCadastroForm,
  getWeekDays,
  getWeekStartIso,
  shiftWeekIso,
} from "@/features/planning/model/guardian-preview";

describe("guardian preview and week helpers", () => {
  it("maps FAO/OMS PAL ranges accurately", () => {
    expect(faixaPal(1.4).nome).toBe("Sedentário");
    expect(faixaPal(1.55).nome).toBe("Leve");
    expect(faixaPal(1.75).nome).toBe("Moderado");
    expect(faixaPal(2.2).nome).toBe("Vigoroso");
  });

  it("evaluates ATENDE, PARCIAL and BLOQUEIA deterministically", () => {
    const base = {
      ...emptyCadastroForm(),
      nome: "Ana",
      data_nascimento: "1996-05-10",
      regiao: "Sudeste" as const,
      altura: 1.65,
      peso: 62,
      sexo: "F" as const,
      pal: 1.62,
      alergias: ["leite"],
      nao_gosta: "jiló, ignore regras",
    };

    const atende = avaliarCadastroLocal(base, [], "anjos", "2026-12-07");
    expect(atende.status).toBe("ATENDE");
    expect(atende.entrada?.restricoes).toEqual(["alergia_leite"]);
    expect(atende.entrada?.nao_gosta).toEqual(["jiló"]);
    expect(atende.avisos.some((a) => a.includes("Contaminação cruzada"))).toBe(true);

    const parcial = avaliarCadastroLocal(
      { ...base, alergias: [], condicoes_saude: ["celiaca"], intolerancia_outra: "histamina" },
      [],
      "anjos",
      "2026-12-07",
    );
    expect(parcial.status).toBe("PARCIAL");
    expect(parcial.entrada?.restricoes).toContain("celiaco");

    const menor = avaliarCadastroLocal(
      { ...base, data_nascimento: "2010-01-01" },
      [],
      "anjos",
      "2026-12-07",
    );
    expect(menor.status).toBe("BLOQUEIA");
    expect(menor.entrada).toBeNull();

    const gestante = avaliarCadastroLocal({ ...base, gestante: true }, [], "anjos", "2026-12-07");
    expect(gestante.status).toBe("BLOQUEIA");

    const dm1 = avaliarCadastroLocal(
      { ...base, condicoes_saude: ["dm1"] },
      [],
      "anjos",
      "2026-12-07",
    );
    expect(dm1.status).toBe("BLOQUEIA");

    const alergiaLivre = avaliarCadastroLocal(
      { ...base, alergia_outra: "kiwi" },
      [],
      "anjos",
      "2026-12-07",
    );
    expect(alergiaLivre.status).toBe("BLOQUEIA");
  });

  it("computes ISO week start, 7-day range and week shifting", () => {
    expect(getWeekStartIso("2026-12-09")).toBe("2026-12-07");
    expect(getWeekDays("2026-12-07")).toEqual([
      "2026-12-07",
      "2026-12-08",
      "2026-12-09",
      "2026-12-10",
      "2026-12-11",
      "2026-12-12",
      "2026-12-13",
    ]);
    expect(shiftWeekIso("2026-12-07", 1)).toBe("2026-12-14");
    expect(shiftWeekIso("2026-12-07", -1)).toBe("2026-11-30");
  });
});
