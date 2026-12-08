/**
 * O modelo da LLM do Montador: fixo, da OpenAI, com a chave que o Lucas tem.
 * A chave vem SÓ da variável de ambiente OPENAI_API_KEY (infra/.env), nunca do código.
 * Rode só no servidor: a chave nunca pode ir para o navegador.
 */
import { createOpenAI } from "@ai-sdk/openai";

export const MODELO = "gpt-4o-mini";

export function modeloPadrao() {
  const apiKey = process.env.OPENAI_API_KEY;
  if (!apiKey)
    throw new Error("Defina OPENAI_API_KEY no ambiente (infra/.env) para usar a LLM do Montador.");
  return createOpenAI({ apiKey })(MODELO);
}
