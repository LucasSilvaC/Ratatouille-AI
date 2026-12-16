import { describe, expect, it } from "vitest";

import { docSections } from "@/features/documentation/model/catalog";
import {
  buildDocSearchIndex,
  highlightSegments,
  searchDocs,
} from "@/features/documentation/model/search";

const index = buildDocSearchIndex();

describe("busca da documentação", () => {
  it("indexa uma entrada por seção e por tópico", () => {
    const headings = docSections.flatMap((section) =>
      section.blocks.filter((block) => block.kind === "heading"),
    );
    expect(index).toHaveLength(docSections.length + headings.length);
  });

  it("encontra o tópico pelo título ignorando acentos e maiúsculas", () => {
    const [first] = searchDocs(index, "GUARDIAO");
    expect(first?.entry.href).toBe("/documentacao/guardiao");
  });

  it("encontra itens-chave no texto e aponta para o tópico", () => {
    const results = searchDocs(index, "bm25");
    expect(results[0]?.entry.href).toBe("/documentacao/nutripedia-rag#pipeline");
    expect(results[0]?.snippet.toLowerCase()).toContain("bm25");
  });

  it("exige todos os termos e não devolve nada para consulta vazia", () => {
    expect(searchDocs(index, "   ")).toEqual([]);
    expect(searchDocs(index, "som xyzinexistente")).toEqual([]);
  });

  it("não mantém o agente removido", () => {
    expect(searchDocs(index, "roteador")).toEqual([]);
  });

  it("marca os trechos encontrados preservando o texto original", () => {
    expect(highlightSegments("Nutripédia (RAG)", ["nutripedia"])).toEqual([
      { text: "Nutripédia", match: true },
      { text: " (RAG)", match: false },
    ]);
  });
});
