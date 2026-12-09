/**
 * Sobe o servidor HTTP da LLM do Montador (usado pela demo em Streamlit).
 *
 *   1. suba a API de IA:      cd apps/ai-api && uv run uvicorn ratatouille_ai_api.main:app --port 8100
 *   2. defina a chave:        export OPENAI_API_KEY=...   (só no ambiente; nunca no código)
 *   3. suba este servidor:    pnpm --filter @ratatouille/montador-agent servidor
 *
 * Variáveis: AI_API_URL (padrão http://localhost:8100) e MONTADOR_AGENTE_PORTA (padrão 8200).
 */
import { clienteHttp, modeloPadrao } from "../src";
import { criarServidor } from "../src/servidor";

const porta = Number(process.env.MONTADOR_AGENTE_PORTA ?? 8200);
const servidor = criarServidor({ modelo: modeloPadrao, cliente: clienteHttp() });
servidor.listen(porta, "127.0.0.1", () => {
  const chave = process.env.OPENAI_API_KEY ? "definida" : "NÃO definida (o /chat vai falhar)";
  console.log(`LLM do Montador em http://127.0.0.1:${porta} (OPENAI_API_KEY ${chave})`);
});
