import type { AddressInfo } from "node:net";

import { MockLanguageModelV4 } from "ai/test";
import { afterEach, describe, expect, it } from "vitest";

import type { ClienteMontador } from "../src";
import { criarServidor } from "../src/servidor";

const uso = {
  inputTokens: { total: 1, noCache: 1, cacheRead: undefined, cacheWrite: undefined },
  outputTokens: { total: 1, text: 1, reasoning: undefined },
};
const SESSAO = "0123456789abcdef0123456789abcdef";

function modeloQueEvitaLimao() {
  let passo = 0;
  return new MockLanguageModelV4({
    doGenerate: async () =>
      passo++ === 0
        ? {
            content: [
              {
                type: "tool-call",
                toolCallId: "c1",
                toolName: "evitar_alimento",
                input: JSON.stringify({ termo: "limão" }),
              },
            ],
            finishReason: { unified: "tool-calls", raw: undefined },
            usage: uso,
            warnings: [],
          }
        : {
            content: [{ type: "text", text: "Pronto, limão não aparece mais." }],
            finishReason: { unified: "stop", raw: undefined },
            usage: uso,
            warnings: [],
          },
  });
}

const chamadas: Array<{ sessaoId: string; tarefa: string; corpo?: object }> = [];
const cliente: ClienteMontador = {
  criarSessao: async () => {
    throw new Error("não usado");
  },
  tarefa: async (sessaoId, tarefa, corpo) => {
    chamadas.push({ sessaoId, tarefa, corpo });
    return { pedido: { termo: "limao", origem: "conversa", motivo: "pedido na conversa" } };
  },
};

let fechar: (() => void) | undefined;
afterEach(() => fechar?.());

async function subir() {
  const servidor = criarServidor({ modelo: modeloQueEvitaLimao, cliente });
  await new Promise<void>((ok) => servidor.listen(0, "127.0.0.1", ok));
  fechar = () => servidor.close();
  return `http://127.0.0.1:${(servidor.address() as AddressInfo).port}`;
}

describe("servidor da LLM do Montador", () => {
  it("roda o agente e devolve texto, tarefas e mensagens", async () => {
    const base = await subir();
    const r = await fetch(`${base}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        sessao_id: SESSAO,
        mensagens: [{ role: "user", content: "não quero limão" }],
      }),
    });
    expect(r.status).toBe(200);
    const corpo = (await r.json()) as { texto: string; tarefas: unknown[]; mensagens: unknown[] };
    expect(corpo.texto).toBe("Pronto, limão não aparece mais.");
    expect(corpo.tarefas).toEqual([
      {
        ferramenta: "evitar_alimento",
        entrada: { termo: "limão" },
        resultado: { pedido: { termo: "limao", origem: "conversa", motivo: "pedido na conversa" } },
      },
    ]);
    expect(corpo.mensagens.length).toBeGreaterThan(0);
    expect(chamadas.at(-1)).toEqual({
      sessaoId: SESSAO,
      tarefa: "evitar",
      corpo: { termo: "limão" },
    });
  });

  it("recusa pedido mal formado e rota desconhecida", async () => {
    const base = await subir();
    const ruim = await fetch(`${base}/chat`, {
      method: "POST",
      body: JSON.stringify({ sessao_id: "x", mensagens: [] }),
    });
    expect(ruim.status).toBe(422);
    expect((await fetch(`${base}/outra`)).status).toBe(404);
    expect((await fetch(`${base}/health`)).status).toBe(200);
  });
});
