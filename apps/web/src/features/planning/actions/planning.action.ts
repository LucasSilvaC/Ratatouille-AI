"use server";

import { z } from "zod";

import { traduzirRefeicoesCadastro } from "@/features/planning/model/guardian-preview";
import { authService } from "@/server/auth-composition";
import {
  PlanningApiError,
  planningService,
  type ApplyPlanningPreferenceInput,
  type PlanningPreferencesData,
  type PlanningPreferenceMutation,
  type BuscarSubstitutosInput,
  type EscolherOpcaoInput,
  type GerarDiasInput,
  type PerfilEnvelope,
  type PlanejamentoDiario,
  type PlanningWorkspaceData,
  type ResultadoSubstitutos,
  type SalvarPerfilInput,
  type SemanaPlanejada,
  type TrocarAlimentoInput,
} from "@/server/planning-composition";
import { readSession, writeSession } from "@/server/presentation/auth/session-cookies";

export type PlanningErrorCode =
  "unauthorized" | "conflict" | "throttled" | "unavailable" | "validation" | "not_found" | "error";

export type PlanningActionResult<T> =
  | { ok: true; data: T }
  | { ok: false; code: PlanningErrorCode; message: string; fields?: Record<string, string[]> };

const isoDateSchema = z.string().regex(/^\d{4}-\d{2}-\d{2}$/);
const regiaoSchema = z.enum(["Brasil", "Norte", "Nordeste", "Centro-Oeste", "Sudeste", "Sul"]);
const metodoSchema = z.enum(["anjos", "eer2023"]);
const politicaSchema = z.enum(["bandit", "fixa", "aleatoria"]);
const refeicaoChaveSchema = z.enum([
  "cafe_da_manha",
  "lanche_da_manha",
  "almoco",
  "lanche",
  "lanche_da_tarde",
  "jantar",
]);
const grupoAlimentoSchema = z.enum(["proteina", "carboidrato", "leguminosa", "legumes", "fruta"]);
const tipoNaoMisturarSchema = z.enum(["carne", "ave", "peixe", "frutos_do_mar", "laticinio"]);

const salvarPerfilSchema = z.object({
  cadastro: z.object({
    nome: z.string().max(60),
    pronome: z.string().max(30),
    data_nascimento: isoDateSchema,
    regiao: regiaoSchema,
    altura: z.number().min(1).max(2.5),
    peso: z.number().min(30).max(300),
    sexo: z.enum(["F", "M"]),
    gestante: z.boolean(),
    amamentando: z.boolean(),
    pal: z.number().min(1.4).max(2.4),
    estilo_alimentar: z.string().min(1),
    alergias: z.array(z.string()),
    alergia_outra: z.string().max(120),
    intolerancias: z.array(z.string()),
    intolerancia_outra: z.string().max(120),
    condicoes_saude: z.array(z.string()),
    refeicoes: z.array(z.string()).refine((items) => traduzirRefeicoesCadastro(items) !== null, {
      message: "Selecione as 3 refeições principais ou as 5 refeições completas.",
    }),
    nao_gosta: z.string().max(300),
  }),
  nao_misturar: z.array(z.tuple([tipoNaoMisturarSchema, tipoNaoMisturarSchema])),
  metodo: metodoSchema,
  versao: z.number().int().nonnegative().optional(),
});

const gerarDiasSchema = z.object({
  data_inicio: isoDateSchema,
  quantidade_dias: z.number().int().min(1).max(14),
  politica: politicaSchema,
});

const escolherSchema = z.object({
  data: isoDateSchema,
  versao: z.number().int().positive(),
  refeicao: refeicaoChaveSchema,
  posicao: z.number().int().min(0).max(2),
});

const substitutosSchema = z.object({
  data: isoDateSchema,
  refeicao: refeicaoChaveSchema,
  posicao: z.number().int().min(0).max(2),
  grupo: grupoAlimentoSchema,
  n: z.number().int().min(1).max(20).optional(),
});

const trocarSchema = z.object({
  data: isoDateSchema,
  versao: z.number().int().positive(),
  refeicao: refeicaoChaveSchema,
  posicao: z.number().int().min(0).max(2),
  grupo: grupoAlimentoSchema,
  codigo_novo: z.string().min(1).max(32),
});

function mapError(error: unknown): PlanningActionResult<never> {
  if (!(error instanceof PlanningApiError)) {
    return {
      ok: false,
      code: "error",
      message: "Não foi possível comunicar com o serviço de planejamento. Tente novamente.",
    };
  }
  switch (error.status) {
    case 401:
      return { ok: false, code: "unauthorized", message: "Sua sessão expirou. Entre novamente." };
    case 404:
      return {
        ok: false,
        code: "not_found",
        message: "Planejamento não encontrado para esta data.",
      };
    case 409:
      return {
        ok: false,
        code: "conflict",
        message: "Os dados foram atualizados em outra ação. Recarregue antes de tentar novamente.",
      };
    case 429:
      return {
        ok: false,
        code: "throttled",
        message: "Muitas solicitações em sequência. Aguarde alguns segundos e tente novamente.",
      };
    case 503:
      return {
        ok: false,
        code: "unavailable",
        message: "O motor de planejamento ou o catálogo está temporariamente indisponível.",
      };
    case 400:
      return {
        ok: false,
        code: "validation",
        message: "Confira os dados informados antes de continuar.",
        fields: error.fields,
      };
    default:
      return {
        ok: false,
        code: "error",
        message: "Não foi possível concluir a operação no planejamento.",
      };
  }
}

async function withSession<T>(
  run: (access: string) => Promise<T>,
): Promise<PlanningActionResult<T>> {
  const { access, refresh } = await readSession();
  if (!access || !refresh) {
    return { ok: false, code: "unauthorized", message: "Sua sessão expirou. Entre novamente." };
  }
  try {
    return { ok: true, data: await run(access) };
  } catch (error) {
    if (error instanceof PlanningApiError && error.status === 401 && refresh) {
      let renewed: { access: string; refresh?: string };
      try {
        renewed = await authService.renew(refresh);
        await writeSession({ access: renewed.access, refresh: renewed.refresh ?? refresh });
      } catch {
        return { ok: false, code: "unauthorized", message: "Sua sessão expirou. Entre novamente." };
      }
      try {
        return { ok: true, data: await run(renewed.access) };
      } catch (retryError) {
        return mapError(retryError);
      }
    }
    return mapError(error);
  }
}

export async function loadPlanningWorkspaceAction(
  referenceDateIso?: string,
): Promise<PlanningActionResult<PlanningWorkspaceData>> {
  if (referenceDateIso !== undefined && !isoDateSchema.safeParse(referenceDateIso).success) {
    return { ok: false, code: "validation", message: "Data de referência inválida." };
  }
  return withSession((token) => planningService.loadWorkspace(token, referenceDateIso));
}

export async function saveProfileAction(
  input: SalvarPerfilInput,
): Promise<PlanningActionResult<PerfilEnvelope>> {
  const parsed = salvarPerfilSchema.safeParse(input);
  if (!parsed.success) {
    return {
      ok: false,
      code: "validation",
      message: "Confira os campos obrigatórios do cadastro.",
    };
  }
  return withSession((token) => planningService.saveProfile(token, parsed.data));
}

export async function generateWeekAction(
  input: GerarDiasInput,
): Promise<PlanningActionResult<SemanaPlanejada>> {
  const parsed = gerarDiasSchema.safeParse(input);
  if (!parsed.success) {
    return { ok: false, code: "validation", message: "Parâmetros de geração inválidos." };
  }
  return withSession((token) => planningService.generateWeek(token, parsed.data));
}

export async function chooseMealOptionAction(
  input: EscolherOpcaoInput,
): Promise<PlanningActionResult<PlanejamentoDiario>> {
  const parsed = escolherSchema.safeParse(input);
  if (!parsed.success) {
    return { ok: false, code: "validation", message: "Escolha de refeição inválida." };
  }
  return withSession((token) => planningService.chooseOption(token, parsed.data));
}

export async function loadSubstitutesAction(
  input: BuscarSubstitutosInput,
): Promise<PlanningActionResult<ResultadoSubstitutos>> {
  const parsed = substitutosSchema.safeParse(input);
  if (!parsed.success) {
    return { ok: false, code: "validation", message: "Parâmetros de substituição inválidos." };
  }
  return withSession((token) => planningService.getSubstitutes(token, parsed.data));
}

export async function swapIngredientAction(
  input: TrocarAlimentoInput,
): Promise<PlanningActionResult<PlanejamentoDiario>> {
  const parsed = trocarSchema.safeParse(input);
  if (!parsed.success) {
    return { ok: false, code: "validation", message: "Parâmetros de troca inválidos." };
  }
  return withSession((token) => planningService.swapIngredient(token, parsed.data));
}

export async function deleteDayAction(
  data: string,
  versao: number,
): Promise<PlanningActionResult<void>> {
  if (!isoDateSchema.safeParse(data).success || !Number.isInteger(versao) || versao < 1) {
    return { ok: false, code: "validation", message: "Dados inválidos para remoção do dia." };
  }
  return withSession((token) => planningService.deleteDay(token, data, versao));
}

export async function loadPlanningPreferencesAction(
  sessaoId: string,
): Promise<PlanningActionResult<PlanningPreferencesData>> {
  if (!z.string().uuid().safeParse(sessaoId).success) {
    return { ok: false, code: "validation", message: "Sessão de planejamento inválida." };
  }
  return withSession((token) => planningService.loadPreferences(token, sessaoId));
}

export async function applyPlanningPreferenceAction(
  input: ApplyPlanningPreferenceInput,
): Promise<PlanningActionResult<PlanningPreferenceMutation>> {
  const parsed = z
    .object({
      sessaoId: z.string().uuid(),
      versao: z.number().int().positive(),
      ferramenta: z.enum(["evitar_alimento", "preferir_menos"]),
      termo: z
        .string()
        .trim()
        .min(2)
        .max(40)
        .regex(/^[\p{L}][\p{L} \-]+$/u),
    })
    .strict()
    .safeParse(input);
  if (!parsed.success) {
    return {
      ok: false,
      code: "validation",
      message: "Informe um alimento com 2 a 40 letras, espaços ou hífens.",
    };
  }
  return withSession((token) => planningService.applyPreference(token, parsed.data));
}
