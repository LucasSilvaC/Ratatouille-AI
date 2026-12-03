/**
 * Conversa no terminal com a LLM do Montador.
 *
 *   1. suba a API de IA:      cd apps/ai-api && uv run uvicorn ratatouille_ai_api.main:app --port 8100
 *   2. defina a chave:        export OPENAI_API_KEY=...   (ou coloque em infra/.env)
 *   3. converse:              pnpm --filter @ratatouille/montador-agent conversa
 *
 * Opcional: MONTADOR_ENTRADA=caminho/entrada.json para outro perfil (formato de entrada_planejador.schema.json).
 * Cada linha mostra quais tarefas a LLM puxou antes de responder.
 */
import { readFileSync } from "node:fs";
import { stdin as input, stdout as output } from "node:process";
import { createInterface } from "node:readline/promises";

import type { ModelMessage } from "ai";

import { clienteHttp, criarAgenteMontador, modeloPadrao } from "../src";

const entrada = process.env.MONTADOR_ENTRADA
  ? JSON.parse(readFileSync(process.env.MONTADOR_ENTRADA, "utf8"))
  : {
      dados_dri: { sexo: "F", idade: 30, altura_cm: 165, peso_kg: 60, atividade: "pouco_ativo" },
      regiao: "Nordeste",
      restricoes: ["sem_porco"],
      nao_gosta: ["jiló"],
    };

const cliente = clienteHttp();
const sessao = await cliente.criarSessao({ entrada, chave_pessoa: "demo" });
const agente = criarAgenteMontador({ modelo: modeloPadrao(), cliente, sessaoId: sessao.sessao_id });
console.log(`Sessão ${sessao.sessao_id} (${sessao.data}). Escreva "sair" para terminar.\n`);

const leitor = createInterface({ input, output });
const historico: ModelMessage[] = [];
for (;;) {
  const pergunta = (await leitor.question("você> ")).trim();
  if (!pergunta || pergunta === "sair") break;
  historico.push({ role: "user", content: pergunta });
  const resultado = await agente.generate({ messages: historico });
  historico.push(...resultado.response.messages);
  const tarefas = resultado.steps.flatMap((s) =>
    s.toolCalls.map((c) => `${c.toolName}(${JSON.stringify(c.input)})`),
  );
  if (tarefas.length) console.log(`  [tarefas: ${tarefas.join(", ")}]`);
  console.log(`montador> ${resultado.text}\n`);
}
leitor.close();
