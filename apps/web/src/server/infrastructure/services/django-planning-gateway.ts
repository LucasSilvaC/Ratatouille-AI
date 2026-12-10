import "server-only";

import { z } from "zod";

import type { PlanningGateway } from "@/server/application/ports/planning-gateway";
import { PlanningApiError } from "@/server/domain/planning/planning-errors";
import type {
  PerfilEnvelope,
  PlanejamentoDiario,
  ResultadoSubstitutos,
} from "@/server/domain/planning/planning-types";

const regiaoSchema = z.enum(["Brasil", "Norte", "Nordeste", "Centro-Oeste", "Sudeste", "Sul"]);
const metodoSchema = z.enum(["anjos", "eer2023"]);
const refeicaoChaveSchema = z.enum([
  "cafe_da_manha",
  "lanche_da_manha",
  "almoco",
  "lanche",
  "lanche_da_tarde",
  "jantar",
]);
const refeicaoProgramadaSchema = z.enum([
  "cafe_da_manha",
  "lanche_da_manha",
  "almoco",
  "lanche_da_tarde",
  "jantar",
]);
const tipoNaoMisturarSchema = z.enum(["carne", "ave", "peixe", "frutos_do_mar", "laticinio"]);
const grupoAlimentoSchema = z.enum(["proteina", "carboidrato", "leguminosa", "legumes", "fruta"]);

const cadastroSchema = z.object({
  nome: z.string(),
  pronome: z.string(),
  data_nascimento: z.string(),
  regiao: regiaoSchema,
  altura: z.number(),
  peso: z.number(),
  sexo: z.enum(["F", "M"]),
  gestante: z.boolean(),
  amamentando: z.boolean(),
  pal: z.number(),
  estilo_alimentar: z.string(),
  alergias: z.array(z.string()),
  alergia_outra: z.string(),
  intolerancias: z.array(z.string()),
  intolerancia_outra: z.string(),
  condicoes_saude: z.array(z.string()),
  refeicoes: z.array(z.string()),
  nao_gosta: z.string(),
});

const avaliacaoSchema = z.object({
  status: z.enum(["ATENDE", "PARCIAL", "BLOQUEIA"]),
  idade: z.number(),
  pal_faixa: z.string(),
  pendencias: z.array(z.string()),
  bloqueios: z.array(z.string()),
  motivos: z.array(z.string()),
  avisos: z.array(z.string()),
  restricoes_fora_schema: z.array(z.string()),
  itens: z.array(
    z.object({
      grupo: z.string(),
      label: z.string(),
      status: z.enum(["ATENDE", "PARCIAL", "NAO"]),
      motivo: z.string(),
    }),
  ),
});

const metasRefeicaoSchema = z.object({
  energia_kcal: z.number(),
  proteina_g: z.number(),
  carboidrato_g: z.number().optional(),
  gordura_g: z.number().optional(),
  fibra_g: z.number(),
  ferro_mg: z.number().optional(),
  vit_b12_mcg: z.number().optional(),
  sodio_mg_max: z.number(),
});

const metasPerfilSchema = z.object({
  energia_dia_kcal: z.number(),
  metodo: metodoSchema,
  refeicoes: z.array(refeicaoChaveSchema),
  avisos_metas: z.array(z.string()),
  metas_refeicoes: z.record(z.string(), metasRefeicaoSchema),
});

const entradaSchema = z.object({
  nome: z.string().optional(),
  dados_dri: z.object({
    sexo: z.enum(["F", "M"]),
    idade: z.number(),
    altura_cm: z.number(),
    peso_kg: z.number(),
    pal: z.number().optional(),
    atividade: z.string().optional(),
    metodo: metodoSchema,
    gestante: z.boolean(),
    amamentando: z.boolean(),
  }),
  regiao: regiaoSchema,
  restricoes: z.array(z.string()),
  nao_misturar: z.array(z.tuple([tipoNaoMisturarSchema, tipoNaoMisturarSchema])),
  nao_gosta: z.array(z.string()),
  avisos: z.array(z.string()),
  refeicoes: z.array(refeicaoProgramadaSchema).optional(),
  refeicoes_por_dia: z.union([z.literal(3), z.literal(5)]).optional(),
});

const perfilSchema = z.object({
  id: z.string(),
  versao: z.number().int(),
  restricoes_versao: z.number().int(),
  sessao_ativa_id: z.string().nullable(),
  cadastro: cadastroSchema,
  nao_misturar: z.array(z.tuple([tipoNaoMisturarSchema, tipoNaoMisturarSchema])),
  metodo: metodoSchema,
  avaliacao: avaliacaoSchema,
  entrada: entradaSchema.nullable(),
  metas: metasPerfilSchema.nullable(),
  atualizado_em: z.string().nullable(),
});

const perfilEnvelopeSchema = z.object({
  existe: z.boolean(),
  perfil: perfilSchema.nullable(),
});

const itemOpcaoSchema = z.object({
  grupo: z.string(),
  codigo: z.string(),
  alimento: z.string(),
  gramas: z.number(),
  porcao_tipica_g: z.number(),
  subtipo: z.string(),
  novidade: z.boolean(),
});

const opcaoRefeicaoSchema = z.object({
  itens: z.array(itemOpcaoSchema),
  totais: z.object({
    energia_kcal: z.number(),
    proteina_g: z.number(),
    carboidrato_g: z.number(),
    gordura_g: z.number(),
    fibra_g: z.number(),
    sodio_mg: z.number(),
    ferro_mg: z.number().nullable().optional(),
    vit_b12_mcg: z.number().nullable().optional(),
  }),
  percentual_da_meta: z.object({
    energia: z.number().nullable(),
    proteina: z.number().nullable(),
    carboidrato: z.number().nullable().optional(),
    fibra: z.number().nullable(),
    ferro: z.number().nullable().optional(),
    vit_b12: z.number().nullable().optional(),
    sodio_do_limite: z.number().nullable(),
  }),
  bem_estar: z.number(),
  nota: z.number(),
  novidade: z.boolean(),
});

const refeicaoPlanejadaSchema = z.object({
  refeicao: z.string(),
  metas: metasRefeicaoSchema,
  avaliacao: z.record(z.string(), z.unknown()),
  sem_opcoes_seguras: z.boolean(),
  motivo: z.string().optional(),
  opcoes: z.array(opcaoRefeicaoSchema),
  posicao_escolhida: z.number().int().nullable(),
});

const diaSchema = z.object({
  id: z.string(),
  data: z.string(),
  versao: z.number().int(),
  perfil_versao: z.number().int(),
  precisa_revalidacao: z.boolean(),
  regiao: regiaoSchema,
  energia_dia_kcal: z.number(),
  metodo_energia: metodoSchema,
  avisos: z.array(z.string()),
  avisos_metas: z.array(z.string()),
  refeicoes: z.record(z.string(), refeicaoPlanejadaSchema),
  atualizado_em: z.string().nullable(),
});

const substitutosSchema = z.object({
  original: z.object({
    grupo: grupoAlimentoSchema,
    codigo: z.string(),
    alimento: z.string(),
    gramas: z.number(),
    porcao_tipica_g: z.number(),
    subtipo: z.string(),
    novidade: z.boolean().optional(),
  }),
  gaveta_no_mapa: z.unknown(),
  substitutos: z.array(
    z.object({
      codigo: z.string(),
      nome: z.string(),
      motivo: z.string(),
      distancia_no_mapa: z.number(),
      por_100g: z.record(z.string(), z.union([z.number(), z.string(), z.null()])),
      comum: z.boolean(),
      gramas: z.number(),
      bem_estar_depois: z.number(),
    }),
  ),
  barrados_pela_trava: z.number().int(),
});

const apiErrorSchema = z.object({
  code: z.string().optional(),
  fields: z.record(z.string(), z.array(z.string())).optional(),
});

async function request(
  token: string,
  path: string,
  options: {
    method?: "GET" | "POST" | "PUT" | "DELETE";
    query?: URLSearchParams;
    body?: object;
    timeoutMs?: number;
  } = {},
) {
  const base = process.env.WEB_AUTH_API_URL || `http://localhost:${process.env.API_PORT || "8000"}`;
  const url = new URL(`/api/planejador/${path}`, base);
  if (options.query) url.search = options.query.toString();

  const response = await fetch(url, {
    method: options.method ?? "GET",
    headers: {
      Accept: "application/json",
      Authorization: `Bearer ${token}`,
      ...(options.body && { "Content-Type": "application/json" }),
    },
    body: options.body && JSON.stringify(options.body),
    cache: "no-store",
    redirect: "error",
    signal: AbortSignal.timeout(options.timeoutMs ?? 10000),
  });

  if (!response.ok) {
    const payload: unknown = await response.json().catch(() => null);
    const parsed = apiErrorSchema.safeParse(payload);
    throw new PlanningApiError(response.status, parsed.data?.code, parsed.data?.fields);
  }
  return response;
}

export const djangoPlanningGateway: PlanningGateway = {
  async getProfile(token) {
    const response = await request(token, "perfil/");
    return perfilEnvelopeSchema.parse(await response.json()) as PerfilEnvelope;
  },

  async saveProfile(token, input) {
    const response = await request(token, "perfil/", { method: "PUT", body: input });
    return perfilEnvelopeSchema.parse(await response.json()) as PerfilEnvelope;
  },

  async listDays(token, inicio, fim) {
    const query = new URLSearchParams({ inicio, fim });
    const response = await request(token, "dias/", { query });
    return z.object({ dias: z.array(diaSchema) }).parse(await response.json())
      .dias as PlanejamentoDiario[];
  },

  async generateDays(token, input) {
    const response = await request(token, "dias/gerar/", {
      method: "POST",
      body: input,
      timeoutMs: 35000,
    });
    return z.object({ dias: z.array(diaSchema) }).parse(await response.json())
      .dias as PlanejamentoDiario[];
  },

  async chooseOption(token, { data, ...body }) {
    const response = await request(token, `dias/${encodeURIComponent(data)}/escolher/`, {
      method: "POST",
      body,
    });
    return z.object({ dia: diaSchema }).parse(await response.json()).dia as PlanejamentoDiario;
  },

  async getSubstitutes(token, { data, ...body }) {
    const response = await request(token, `dias/${encodeURIComponent(data)}/substitutos/`, {
      method: "POST",
      body,
      timeoutMs: 20000,
    });
    return substitutosSchema.parse(await response.json()) as ResultadoSubstitutos;
  },

  async swapIngredient(token, { data, ...body }) {
    const response = await request(token, `dias/${encodeURIComponent(data)}/trocar/`, {
      method: "POST",
      body,
      timeoutMs: 20000,
    });
    return z.object({ dia: diaSchema }).parse(await response.json()).dia as PlanejamentoDiario;
  },

  async deleteDay(token, data, versao) {
    await request(token, `dias/${encodeURIComponent(data)}/`, {
      method: "DELETE",
      body: { versao },
    });
  },
};
