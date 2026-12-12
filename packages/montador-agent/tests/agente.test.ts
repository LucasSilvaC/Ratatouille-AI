import { MockLanguageModelV4 } from "ai/test";
import { describe, expect, it } from "vitest";

import { type ClienteMontador, criarAgenteMontador, ErroMontador } from "../src";

const uso = {
  inputTokens: { total: 1, noCache: 1, cacheRead: undefined, cacheWrite: undefined },
  outputTokens: { total: 1, text: 1, reasoning: undefined },
};

/** Uma LLM de mentira que devolve, em ordem, as respostas dadas (chamadas de ferramenta ou texto). */
function llmRoteirizada(
  roteiro: Array<{ ferramenta: string; entrada: object } | { texto: string }>,
) {
  const prompts: unknown[] = [];
  let passo = 0;
  const modelo = new MockLanguageModelV4({
    doGenerate: async (opcoes) => {
      prompts.push(opcoes.prompt);
      const r = roteiro[Math.min(passo++, roteiro.length - 1)]!;
      if ("texto" in r)
        return {
          content: [{ type: "text", text: r.texto }],
          finishReason: { unified: "stop", raw: undefined },
          usage: uso,
          warnings: [],
        };
      return {
        content: [
          {
            type: "tool-call",
            toolCallId: `c${passo}`,
            toolName: r.ferramenta,
            input: JSON.stringify(r.entrada),
          },
        ],
        finishReason: { unified: "tool-calls", raw: undefined },
        usage: uso,
        warnings: [],
      };
    },
  });
  return { modelo, prompts };
}

function clienteFalso(respostas: Record<string, unknown>) {
  const chamadas: Array<{ sessaoId: string; tarefa: string; corpo?: object }> = [];
  const cliente: ClienteMontador = {
    criarSessao: async () => ({
      sessao_id: "s1",
      data: "2026-12-01",
      refeicoes: ["almoco"],
      energia_dia_kcal: 2000,
      metodo_energia: "anjos",
      restricoes: [],
      avisos: [],
      avisos_metas: [],
      preferencias: { evitar: [], ver_menos: [], criterios_excluidos: [] },
      metas_macro: {
        origem: "padrao",
        faixas_pct: { carboidrato: [45, 65], proteina: [10, 35], gordura: [20, 30] },
        metas_pct: { carboidrato: 60, proteina: 15, gordura: 25 },
        fichas: [],
      },
    }),
    tarefa: async (sessaoId, tarefa, corpo) => {
      chamadas.push({ sessaoId, tarefa, corpo });
      const r = respostas[tarefa.split("?")[0] ?? tarefa]; // a rota sem a query (?visao=usuario)
      if (r instanceof Error) throw r;
      return r;
    },
  };
  return { cliente, chamadas };
}

describe("agente do Montador", () => {
  it("puxa a tarefa do SOM com os argumentos certos e responde com o resultado", async () => {
    const { cliente, chamadas } = clienteFalso({
      substitutos: { substitutos: [{ codigo: "C0042A", nome: "Batata doce, cozida" }] },
    });
    const { modelo, prompts } = llmRoteirizada([
      {
        ferramenta: "substitutos_som",
        entrada: { refeicao: "almoco", posicao: 1, grupo: "carboidrato" },
      },
      { texto: "Pode trocar o arroz por batata doce cozida." },
    ]);
    const agente = criarAgenteMontador({ modelo, cliente, sessaoId: "s1" });

    const r = await agente.generate({ prompt: "não tenho arroz, troca o da opção 2 do almoço" });

    expect(chamadas).toEqual([
      {
        sessaoId: "s1",
        tarefa: "substitutos",
        corpo: { refeicao: "almoco", posicao: 1, grupo: "carboidrato", n: 5 },
      },
    ]);
    expect(r.text).toBe("Pode trocar o arroz por batata doce cozida.");
    expect(JSON.stringify(prompts[1])).toContain("C0042A"); // o resultado da tarefa voltou para a LLM
  });

  it("devolve o erro da tarefa para a LLM em vez de quebrar a conversa", async () => {
    const { cliente } = clienteFalso({
      escolher: new ErroMontador(422, "nenhuma opção mostrada ainda para lanche"),
    });
    const { modelo, prompts } = llmRoteirizada([
      { ferramenta: "registrar_escolha", entrada: { refeicao: "lanche_da_tarde", posicao: 0 } },
      { texto: "Primeiro preciso mostrar as opções do lanche." },
    ]);
    const r = await criarAgenteMontador({ modelo, cliente, sessaoId: "s1" }).generate({
      prompt: "escolhi a 1 do lanche",
    });

    expect(JSON.stringify(prompts[1])).toContain("nenhuma opção mostrada ainda para lanche");
    expect(r.text).toContain("lanche");
  });

  it("evitar_alimento e preferir_menos passam só o termo dito pela pessoa", async () => {
    const { cliente, chamadas } = clienteFalso({
      evitar: { pedido: { termo: "limao", origem: "conversa", motivo: "pedido na conversa" } },
      "ver-menos": { pedido: { termo: "batata", nivel: 1 } },
    });
    const { modelo } = llmRoteirizada([
      { ferramenta: "evitar_alimento", entrada: { termo: "limão" } },
      { ferramenta: "preferir_menos", entrada: { termo: "batata" } },
      { texto: "Pronto: limão não aparece mais e batata vai aparecer menos." },
    ]);
    await criarAgenteMontador({ modelo, cliente, sessaoId: "s1" }).generate({
      prompt: "não quero mais limão, e batata eu não curto muito",
    });
    expect(chamadas).toEqual([
      { sessaoId: "s1", tarefa: "evitar", corpo: { termo: "limão" } },
      { sessaoId: "s1", tarefa: "ver-menos", corpo: { termo: "batata" } },
    ]);
  });

  it("as instruções proíbem prometer exclusão sem ferramenta e expandir categorias", async () => {
    const { INSTRUCOES } = await import("../src/agente");
    expect(INSTRUCOES).toContain("Só diga que algo foi feito");
    expect(INSTRUCOES).toContain("sem ter chamado\n  evitar_alimento com sucesso");
    expect(INSTRUCOES).toContain("Nunca transforme uma categoria");
    expect(INSTRUCOES).toContain("para o Guardião avaliar");
    expect(INSTRUCOES).toContain("Você não muda faixas nem\n  porcentagens");
  });

  it("o erro de evitar_alimento volta para a LLM (ela não pode dizer que excluiu)", async () => {
    const { cliente } = clienteFalso({
      evitar: new ErroMontador(422, "termo inválido: 'ácidos e cítricos'"),
    });
    const { modelo, prompts } = llmRoteirizada([
      { ferramenta: "evitar_alimento", entrada: { termo: "ácidos e cítricos" } },
      { texto: "Não consegui: me diga quais alimentos você quer evitar." },
    ]);
    await criarAgenteMontador({ modelo, cliente, sessaoId: "s1" }).generate({
      prompt: "tira os ácidos",
    });
    expect(JSON.stringify(prompts[1])).toContain("termo inválido");
  });

  it("recusa argumentos fora do contrato antes de chamar a API", async () => {
    const { cliente, chamadas } = clienteFalso({});
    const { modelo } = llmRoteirizada([
      { ferramenta: "opcoes_refeicao", entrada: { refeicao: "ceia" } },
      { texto: "Essa refeição não existe." },
    ]);
    await criarAgenteMontador({ modelo, cliente, sessaoId: "s1" }).generate({
      prompt: "opções da ceia",
    });
    expect(chamadas).toEqual([]);
  });

  it("contrato com o Guardião: avisos e falta de opção segura chegam à LLM, que não inventa", async () => {
    const aviso = "Alergia a amendoim: não há garantia contra contaminação cruzada no preparo.";
    const { cliente } = clienteFalso({
      opcoes: {
        refeicao: "Lanche",
        sem_opcoes_seguras: true,
        motivo: "nenhum alimento permitido para algum grupo de lanche",
        opcoes: [],
        avisos: [aviso],
        avisos_metas: [],
      },
    });
    const { modelo, prompts } = llmRoteirizada([
      { ferramenta: "opcoes_refeicao", entrada: { refeicao: "lanche_da_tarde" } },
      { texto: "Não há opção de lanche que respeite as restrições do seu perfil." },
    ]);
    await criarAgenteMontador({ modelo, cliente, sessaoId: "s1" }).generate({
      prompt: "e o lanche?",
    });

    const segundo = JSON.stringify(prompts[1]);
    expect(segundo).toContain("sem_opcoes_seguras");
    expect(segundo).toContain("contaminação cruzada no preparo");
    expect(segundo).toContain("nunca pode ser omitido"); // a regra está nas instruções do agente
  });

  it("pede as opções na visão do usuário (sem números) e o resumo do dia", async () => {
    const { cliente, chamadas } = clienteFalso({
      opcoes: { refeicao: "Almoço", sem_opcoes_seguras: false, opcoes: [], avisos: [] },
      "resumo-dia": {
        mensagem: "Hoje você consumiu 9 alimentos diferentes de 6 grupos alimentares.",
      },
    });
    const { modelo } = llmRoteirizada([
      { ferramenta: "opcoes_refeicao", entrada: { refeicao: "almoco" } },
      { ferramenta: "resumo_do_dia", entrada: {} },
      { texto: "ok" },
    ]);
    await criarAgenteMontador({ modelo, cliente, sessaoId: "s1" }).generate({
      prompt: "almoço e meu dia",
    });
    expect(chamadas.map((c) => c.tarefa)).toEqual(["opcoes?visao=usuario", "resumo-dia"]);
    const { INSTRUCOES } = await import("../src/agente");
    expect(INSTRUCOES).toContain("Nunca diga gramas, calorias, porcentagens");
  });

  it("para depois de maxPassos mesmo se a LLM continuar chamando ferramentas", async () => {
    const { cliente, chamadas } = clienteFalso({ dia: { refeicoes: {} } });
    const { modelo } = llmRoteirizada([{ ferramenta: "plano_do_dia", entrada: {} }]);
    await criarAgenteMontador({ modelo, cliente, sessaoId: "s1", maxPassos: 3 }).generate({
      prompt: "cardápio",
    });
    expect(chamadas).toHaveLength(3);
  });
});
