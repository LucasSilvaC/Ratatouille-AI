/**
 * Servidor HTTP da LLM do Montador, para a demo em Streamlit (e qualquer outro cliente que não seja TypeScript).
 *
 *   POST /chat   { sessao_id, mensagens }  →  { texto, tarefas, mensagens }
 *   GET  /health
 *
 * - `sessao_id`: a sessão do Planejador já criada na API de IA (ex.: por POST /montador/sessoes/cadastro).
 * - `mensagens`: o histórico da conversa no formato do AI SDK (ModelMessage[]): as mensagens da pessoa e as que
 *   este servidor devolveu antes. O servidor não guarda nada: quem chama guarda o histórico e o reenvia.
 * - `tarefas`: as ferramentas que a LLM chamou nesta vez (nome, entrada e o que a API respondeu), para mostrar.
 *
 * Só escuta em 127.0.0.1: a chave da OpenAI fica neste processo e nunca vai para o navegador.
 */
import { createServer, type IncomingMessage, type Server, type ServerResponse } from "node:http";

import type { LanguageModel, ModelMessage } from "ai";
import { z } from "zod";

import { criarAgenteMontador } from "./agente";
import type { ClienteMontador } from "./cliente";

const MAX_CORPO = 512 * 1024;

const PedidoChat = z.object({
  sessao_id: z.string().regex(/^[0-9a-f]{32}$/, "sessao_id inválido"),
  mensagens: z.array(z.record(z.string(), z.unknown())).min(1).max(80),
});

export interface Tarefa {
  ferramenta: string;
  entrada: unknown;
  resultado: unknown;
}

export interface RespostaChat {
  texto: string;
  tarefas: Tarefa[];
  mensagens: ModelMessage[];
}

/** Uma rodada de conversa: roda o agente no histórico dado e devolve a resposta e as tarefas chamadas. */
export async function conversar(opcoes: {
  modelo: LanguageModel;
  cliente: ClienteMontador;
  sessaoId: string;
  mensagens: ModelMessage[];
}): Promise<RespostaChat> {
  const agente = criarAgenteMontador({
    modelo: opcoes.modelo,
    cliente: opcoes.cliente,
    sessaoId: opcoes.sessaoId,
  });
  const resultado = await agente.generate({ messages: opcoes.mensagens });
  const tarefas = resultado.steps.flatMap((passo) =>
    passo.toolCalls.map((chamada) => ({
      ferramenta: chamada.toolName,
      entrada: chamada.input,
      resultado: passo.toolResults.find((r) => r.toolCallId === chamada.toolCallId)?.output ?? null,
    })),
  );
  return { texto: resultado.text, tarefas, mensagens: resultado.response.messages };
}

function responder(res: ServerResponse, status: number, corpo: object) {
  res.writeHead(status, { "Content-Type": "application/json; charset=utf-8" });
  res.end(JSON.stringify(corpo));
}

async function lerJson(req: IncomingMessage): Promise<unknown> {
  let tamanho = 0;
  const partes: Buffer[] = [];
  for await (const parte of req) {
    tamanho += (parte as Buffer).length;
    if (tamanho > MAX_CORPO) throw new Error("corpo grande demais");
    partes.push(parte as Buffer);
  }
  return JSON.parse(Buffer.concat(partes).toString("utf8"));
}

/** O servidor, sem começar a escutar (quem chama faz `.listen`). */
export function criarServidor(opcoes: {
  modelo: () => LanguageModel;
  cliente: ClienteMontador;
}): Server {
  return createServer(async (req, res) => {
    try {
      if (req.method === "GET" && req.url === "/health") return responder(res, 200, { ok: true });
      if (req.method !== "POST" || req.url !== "/chat")
        return responder(res, 404, { erro: "use POST /chat ou GET /health" });
      const pedido = PedidoChat.safeParse(await lerJson(req));
      if (!pedido.success) return responder(res, 422, { erro: pedido.error.issues[0]?.message });
      const resposta = await conversar({
        modelo: opcoes.modelo(),
        cliente: opcoes.cliente,
        sessaoId: pedido.data.sessao_id,
        mensagens: pedido.data.mensagens as unknown as ModelMessage[],
      });
      return responder(res, 200, resposta);
    } catch (erro) {
      // a mensagem do erro (ex.: falta OPENAI_API_KEY) volta para quem chamou; a chave nunca aparece nela
      return responder(res, 500, { erro: erro instanceof Error ? erro.message : String(erro) });
    }
  });
}
