import { describe, expect, it } from "vitest";

import { emojiAlimento, nomeCurtoAlimento } from "@/features/planning/model/food-display";

describe("nomeCurtoAlimento", () => {
  it.each([
    ["Carne, porco, pernil, frita (c/ óleo de soja), c/ sal, Sus scrofa", "Carne de porco"],
    ["Carne, boi, de segunda (acém, capa de contrafilé), cozida", "Carne bovina"],
    ["Carne, frango, inteiro, s/ pele, frita (c/ óleo de soja)", "Frango"],
    ["Pão, trigo, leite, industrializado (média de diferentes marcas)", "Pão"],
    ["Mandioca (aipim, macaxeira), s/ casca, cozida, s/ sal", "Mandioca"],
    ["Crustáceo, camarão, s/ casca, refogado (c/ óleo de soja)", "Camarão"],
    ["Feijão, preto, cozido, s/ sal", "Feijão preto"],
    ["Salada, alface americana, crua", "Salada de alface americana"],
    ["Ovo, galinha, inteiro, frito (c/ óleo de soja), c/ sal", "Ovo"],
    ["Tapioca, sem manteiga, sem recheio", "Tapioca"],
  ])("%s → %s", (nome, curto) => {
    expect(nomeCurtoAlimento(nome)).toBe(curto);
  });
});

describe("emojiAlimento", () => {
  it.each([
    ["Carne, porco, pernil, frita (c/ óleo de soja)", "proteina", "🥓"],
    ["Carne, frango, inteiro, frito (c/ óleo de soja)", "proteina", "🍗"],
    ["Carne, boi, patinho, s/ gordura", "proteina", "🥩"],
    ["Ovo, galinha, inteiro, frito", "proteina", "🥚"],
    ["Pão, trigo, leite, industrializado", "carboidrato", "🍞"],
    ["Mandioca (aipim, macaxeira), s/ casca, cozida", "carboidrato", "🍠"],
    ["Crustáceo, camarão, s/ casca", "proteina", "🦐"],
    ["Arroz, integral, cozido", "carboidrato", "🍚"],
    ["Banana, prata", "Fruta", "🍌"],
    ["Salada, macarrão", "carboidrato", "🍝"],
  ])("%s → %s", (nome, grupo, emoji) => {
    expect(emojiAlimento(nome, grupo)).toBe(emoji);
  });

  it("ignores cooking details such as the frying oil and falls back to the group", () => {
    expect(emojiAlimento("Carne, rã, frita (c/ óleo de soja)", "proteina")).toBe("🥩");
    expect(emojiAlimento("Ora-pro-nobis, folhas e talos", "legumes")).toBe("🥬");
    expect(emojiAlimento("Xpto desconhecido", "leguminosa")).toBe("🫘");
  });
});
