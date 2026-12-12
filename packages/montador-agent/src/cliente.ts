/**
 * Cliente HTTP das tarefas do Montador (apps/ai-api). As ferramentas do agente só falam com esta
 * interface, então os testes trocam o HTTP por um cliente falso.
 */

export type Refeicao =
  "cafe_da_manha" | "lanche_da_manha" | "almoco" | "lanche_da_tarde" | "jantar";
export type Grupo = "proteina" | "carboidrato" | "leguminosa" | "legumes" | "verduras" | "fruta";

/** O que POST /montador/sessoes devolve. `avisos` são os do Guardião (ex.: contaminação cruzada). */
export interface SessaoCriada {
  sessao_id: string;
  data: string;
  refeicoes: Refeicao[];
  energia_dia_kcal: number;
  metodo_energia: string;
  restricoes: string[];
  avisos: string[];
  avisos_metas: string[];
  preferencias: Preferencias;
  metas_macro: MetasMacro;
}

/** Faixas e metas de macronutrientes em uso (% da energia) e de onde vieram (fichas revisadas do Guardião). */
export interface MetasMacro {
  origem: "padrao" | "guardiao";
  faixas_pct: {
    carboidrato: [number, number];
    proteina: [number, number];
    gordura: [number, number];
  };
  metas_pct: { carboidrato: number; proteina: number; gordura: number };
  fichas: { motivo?: string; fonte?: string; revisado_por?: string }[];
}

/** Critério que o Guardião mandou excluir (ex.: frituras), com o motivo e a fonte. */
export interface CriterioExcluido {
  criterio: "frituras" | "ultraprocessados" | "embutidos";
  motivo: string;
  fonte?: string;
}

/** Pedido de evitar um alimento: do Guardião (ingredientes_excluidos, com motivo e fonte) ou da conversa. */
export interface AlimentoEvitado {
  termo: string;
  origem: "guardiao" | "conversa";
  motivo: string;
  fonte?: string;
}

/** O que está sendo evitado e o que aparece menos; vem em toda resposta de opções. */
export interface Preferencias {
  evitar: AlimentoEvitado[];
  ver_menos: { termo: string; nivel: number }[];
  criterios_excluidos: CriterioExcluido[];
}

export interface ClienteMontador {
  criarSessao(pedido: {
    entrada: Record<string, unknown>;
    data?: string;
    chave_pessoa?: string;
    estado_bandit?: Record<string, unknown>;
  }): Promise<SessaoCriada>;
  /** Chama a tarefa `tarefa` da sessão (POST /montador/sessoes/{id}/{tarefa}). */
  tarefa(sessaoId: string, tarefa: string, corpo?: object): Promise<unknown>;
}

/** Erro devolvido pela API de IA: a mensagem é a do Planejador (ex.: "refeição desconhecida: ceia"). */
export class ErroMontador extends Error {
  constructor(
    readonly status: number,
    mensagem: string,
  ) {
    super(mensagem);
  }
}

export function clienteHttp(
  base = process.env.AI_API_URL ?? "http://localhost:8100",
): ClienteMontador {
  async function post(caminho: string, corpo?: object) {
    const resposta = await fetch(new URL(caminho, base), {
      method: "POST",
      headers: { Accept: "application/json", "Content-Type": "application/json" },
      body: JSON.stringify(corpo ?? {}),
      redirect: "error",
      signal: AbortSignal.timeout(30_000),
    });
    const json = (await resposta.json().catch(() => ({}))) as { detail?: unknown };
    if (!resposta.ok) {
      const detalhe =
        typeof json.detail === "string" ? json.detail : JSON.stringify(json.detail ?? "");
      throw new ErroMontador(resposta.status, detalhe || `HTTP ${resposta.status}`);
    }
    return json;
  }
  return {
    criarSessao: (pedido) =>
      post("/montador/sessoes", pedido) as ReturnType<ClienteMontador["criarSessao"]>,
    tarefa: (sessaoId, tarefa, corpo) =>
      post(`/montador/sessoes/${encodeURIComponent(sessaoId)}/${tarefa}`, corpo),
  };
}
