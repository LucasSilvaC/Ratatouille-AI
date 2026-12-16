import { z } from "zod";

import rawSnapshot from "./admin-snapshot.json";

import type { PlanningActionResult } from "@/features/planning/actions/planning.action";
import {
  getTodayIso,
  getWeekDays,
  getWeekStartIso,
} from "@/features/planning/model/guardian-preview";
import type {
  PerfilPlanejador,
  PlanejamentoDiario,
  PlanningWorkspaceData,
} from "@/features/planning/model/planning.types";
import type { PlanningActions } from "@/features/planning/view-models/planning-runtime";

const snapshot = rawSnapshot as unknown as { perfil: PerfilPlanejador; dias: PlanejamentoDiario[] };
export const DEMO_STORAGE_KEY = "ratatouille-documentacao:v1";
const dateSchema = z.iso.date();
const profileInputSchema = z.object({
  cadastro: z.object({
    nome: z.string().max(60),
    pronome: z.string().max(30),
    data_nascimento: dateSchema,
    regiao: z.enum(["Brasil", "Norte", "Nordeste", "Centro-Oeste", "Sudeste", "Sul"]),
    altura: z.number().min(1).max(2.5),
    peso: z.number().min(30).max(300),
    sexo: z.enum(["M", "F"]),
    gestante: z.boolean(),
    amamentando: z.boolean(),
    pal: z.number().min(1.4).max(2.4),
    estilo_alimentar: z.string(),
    alergias: z.array(z.string()),
    alergia_outra: z.string(),
    intolerancias: z.array(z.string()),
    intolerancia_outra: z.string(),
    condicoes_saude: z.array(z.string()),
    refeicoes: z.array(z.string()),
    nao_gosta: z.string(),
  }),
  nao_misturar: z.array(
    z.tuple([
      z.enum(["carne", "ave", "peixe", "frutos_do_mar", "laticinio"]),
      z.enum(["carne", "ave", "peixe", "frutos_do_mar", "laticinio"]),
    ]),
  ),
  metodo: z.enum(["anjos", "eer2023"]),
});
const daySchema = z.object({
  template: z
    .number()
    .int()
    .min(0)
    .max(snapshot.dias.length - 1),
  version: z.number().int().positive(),
  choices: z.record(z.string(), z.number().int().min(0).max(2)),
});
const stateSchema = z.object({
  version: z.literal(1),
  cycle: z.number().int().nonnegative(),
  days: z.record(dateSchema, daySchema),
  profile: profileInputSchema.optional(),
  profileVersion: z.number().int().positive().optional(),
});
type DemoState = z.infer<typeof stateSchema>;
const emptyState = (): DemoState => ({ version: 1, cycle: 0, days: {} });
const clone = <T>(content: T): T => structuredClone(content);
const unavailable = async (): Promise<PlanningActionResult<never>> => ({
  ok: false,
  code: "validation",
  message:
    "Este recurso não está disponível na demonstração. Explore os cardápios prontos e as opções de refeição.",
});
const profileNotice =
  "Os cardápios prontos usam somente o perfil original da demonstração. Restaure a demonstração para gerar novamente; alterações no perfil não recebem uma nova análise clínica.";
function isBaseProfile(state: DemoState) {
  const input = state.profile ?? snapshot.perfil;
  return (
    Object.entries(snapshot.perfil.cadastro).every(
      ([key, content]) =>
        key === "nome" ||
        key === "pronome" ||
        JSON.stringify(input.cadastro[key as keyof typeof input.cadastro]) ===
          JSON.stringify(content),
    ) &&
    JSON.stringify(input.nao_misturar) === JSON.stringify(snapshot.perfil.nao_misturar) &&
    input.metodo === snapshot.perfil.metodo
  );
}
function resolveProfile(state: DemoState): PerfilPlanejador {
  const profile = {
    ...clone(snapshot.perfil),
    ...clone(state.profile),
    versao: state.profileVersion ?? snapshot.perfil.versao,
  };
  if (!isBaseProfile(state)) {
    profile.entrada = null;
    profile.metas = null;
    profile.restricoes_versao = profile.versao;
    profile.avaliacao = {
      ...profile.avaliacao,
      status: "BLOQUEIA",
      status_guardiao: "PENDENTE",
      guardiao: undefined,
      pendencias: [profileNotice],
      motivos: [profileNotice],
    };
  }
  return profile;
}

export function createDemoRepository(storage: Pick<Storage, "getItem" | "setItem" | "removeItem">) {
  function read(): DemoState {
    try {
      const stored = storage.getItem(DEMO_STORAGE_KEY);
      return stored ? stateSchema.parse(JSON.parse(stored)) : emptyState();
    } catch {
      return emptyState();
    }
  }
  function write(state: DemoState): boolean {
    try {
      storage.setItem(DEMO_STORAGE_KEY, JSON.stringify(state));
      return true;
    } catch {
      return false;
    }
  }
  const storageError: PlanningActionResult<never> = {
    ok: false,
    code: "unavailable",
    message:
      "Não foi possível salvar a demonstração. Permita o armazenamento local e confira o espaço disponível no navegador.",
  };
  function materialize(
    date: string,
    saved: z.infer<typeof daySchema>,
    state: DemoState,
  ): PlanejamentoDiario {
    const day = clone(snapshot.dias[saved.template]!);
    day.id = `demo-${date}`;
    day.data = date;
    day.versao = saved.version;
    day.perfil_versao = state.profileVersion ?? snapshot.perfil.versao;
    day.precisa_revalidacao = !isBaseProfile(state);
    day.atualizado_em = null;
    for (const [key, meal] of Object.entries(day.refeicoes)) {
      if (meal) meal.posicao_escolhida = saved.choices[key] ?? 0;
    }
    return day;
  }
  function load(referenceDate = getTodayIso()): PlanningWorkspaceData {
    const state = read();
    const inicio = getWeekStartIso(referenceDate);
    const dates = getWeekDays(inicio);
    return {
      perfilEnvelope: { existe: true, perfil: resolveProfile(state) },
      semana: {
        inicio,
        fim: dates[6]!,
        dias: dates.flatMap((date) =>
          state.days[date] ? [materialize(date, state.days[date], state)] : [],
        ),
      },
    };
  }
  const actions: PlanningActions = {
    loadPlanningWorkspaceAction: async (referenceDate) => ({ ok: true, data: load(referenceDate) }),
    generateWeekAction: async (input) => {
      if (
        !dateSchema.safeParse(input.data_inicio).success ||
        !Number.isInteger(input.quantidade_dias) ||
        input.quantidade_dias < 1 ||
        input.quantidade_dias > 14
      )
        return { ok: false, code: "validation", message: "Parâmetros de geração inválidos." };
      const state = read();
      if (!isBaseProfile(state)) return { ok: false, code: "validation", message: profileNotice };
      const start = new Date(`${input.data_inicio}T00:00:00Z`).getTime();
      const dates = Array.from({ length: input.quantidade_dias }, (_, offset) =>
        new Date(start + offset * 86400000).toISOString().slice(0, 10),
      );
      dates.forEach((date, offset) => {
        state.days[date] = {
          template: (state.cycle * 7 + offset) % snapshot.dias.length,
          version: (state.days[date]?.version ?? 0) + 1,
          choices: {},
        };
      });
      state.cycle = (state.cycle + 1) % Math.ceil(snapshot.dias.length / 7);
      if (!write(state)) return storageError;
      return {
        ok: true,
        data: {
          inicio: dates[0]!,
          fim: dates.at(-1)!,
          dias: dates.map((date) => materialize(date, state.days[date]!, state)),
        },
      };
    },
    saveProfileAction: async (input) => {
      const parsed = profileInputSchema.safeParse(input);
      if (!parsed.success)
        return { ok: false, code: "validation", message: "Confira os campos do formulário." };
      const state = read();
      if (
        input.versao !== undefined &&
        input.versao !== (state.profileVersion ?? snapshot.perfil.versao)
      )
        return {
          ok: false,
          code: "conflict",
          message: "O perfil mudou em outra aba. Recarregue e revise.",
        };
      state.profile = parsed.data;
      state.profileVersion = (state.profileVersion ?? snapshot.perfil.versao) + 1;
      if (!write(state)) return storageError;
      return { ok: true, data: { existe: true, perfil: resolveProfile(state) } };
    },
    chooseMealOptionAction: async (input) => {
      const state = read();
      const saved = state.days[input.data];
      if (!saved)
        return { ok: false, code: "not_found", message: "Dia não encontrado na demonstração." };
      if (saved.version !== input.versao)
        return { ok: false, code: "conflict", message: "O dia mudou. Recarregue e revise." };
      if (!isBaseProfile(state)) return { ok: false, code: "validation", message: profileNotice };
      const day = materialize(input.data, saved, state);
      if (
        !Number.isInteger(input.posicao) ||
        input.posicao < 0 ||
        !day.refeicoes[input.refeicao]?.opcoes[input.posicao]
      )
        return { ok: false, code: "validation", message: "Opção indisponível neste cardápio." };
      saved.choices[input.refeicao] = input.posicao;
      saved.version += 1;
      if (!write(state)) return storageError;
      return { ok: true, data: materialize(input.data, saved, state) };
    },
    deleteDayAction: async (date, version) => {
      const state = read();
      if (!state.days[date])
        return { ok: false, code: "not_found", message: "Dia não encontrado na demonstração." };
      if (state.days[date].version !== version)
        return { ok: false, code: "conflict", message: "O dia mudou. Recarregue e revise." };
      delete state.days[date];
      if (!write(state)) return storageError;
      return { ok: true, data: undefined };
    },
    loadSubstitutesAction: unavailable,
    swapIngredientAction: unavailable,
    loadPlanningPreferencesAction: unavailable,
    applyPlanningPreferenceAction: unavailable,
  };
  return { actions, load, reset: () => storage.removeItem(DEMO_STORAGE_KEY) };
}
