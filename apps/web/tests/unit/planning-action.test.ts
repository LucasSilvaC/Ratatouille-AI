import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const cookieJar = vi.hoisted(() => ({
  access: "test-access",
  refresh: "test-refresh",
  setCalls: [] as Array<{ name: string; value: string }>,
}));

vi.mock("server-only", () => ({}));
vi.mock("next/headers", () => ({
  cookies: async () => ({
    get: (name: string) => {
      if (name === "ratatouille_access" && cookieJar.access) return { value: cookieJar.access };
      if (name === "ratatouille_refresh" && cookieJar.refresh) return { value: cookieJar.refresh };
      return undefined;
    },
    set: (name: string, value: string) => {
      cookieJar.setCalls.push({ name, value });
      if (name === "ratatouille_access") cookieJar.access = value;
      if (name === "ratatouille_refresh") cookieJar.refresh = value;
    },
  }),
}));

import {
  chooseMealOptionAction,
  generateWeekAction,
  loadPlanningWorkspaceAction,
  loadSubstitutesAction,
  saveProfileAction,
  swapIngredientAction,
} from "@/features/planning/actions/planning.action";
import type { CadastroForm, PlanejamentoDiario } from "@/server/domain/planning/planning-types";

const sampleCadastro: CadastroForm = {
  nome: "Ana",
  pronome: "ela/dela",
  data_nascimento: "1996-05-10",
  regiao: "Sudeste",
  altura: 1.65,
  peso: 62,
  sexo: "F",
  gestante: false,
  amamentando: false,
  pal: 1.62,
  estilo_alimentar: "onivora",
  alergias: ["leite"],
  alergia_outra: "",
  intolerancias: [],
  intolerancia_outra: "",
  condicoes_saude: [],
  refeicoes: ["cafe", "almoco", "jantar"],
  nao_gosta: "jiló",
};

function makeDay(dateIso: string, versao = 1): PlanejamentoDiario {
  return {
    id: `day-${dateIso}`,
    data: dateIso,
    versao,
    perfil_versao: 1,
    precisa_revalidacao: false,
    regiao: "Sudeste",
    energia_dia_kcal: 2050,
    metodo_energia: "anjos",
    avisos: [],
    avisos_metas: [],
    refeicoes: {
      almoco: {
        refeicao: "Almoço",
        metas: { energia_kcal: 700, proteina_g: 30, fibra_g: 10, sodio_mg_max: 700 },
        avaliacao: {},
        sem_opcoes_seguras: false,
        opcoes: [
          {
            itens: [
              {
                grupo: "Proteína",
                codigo: "C0001A",
                alimento: "Frango grelhado",
                gramas: 120,
                porcao_tipica_g: 100,
                subtipo: "ave",
                novidade: false,
              },
            ],
            totais: {
              energia_kcal: 680,
              proteina_g: 34,
              carboidrato_g: 80,
              gordura_g: 18,
              fibra_g: 11,
              sodio_mg: 420,
            },
            percentual_da_meta: { energia: 97, proteina: 113, fibra: 110, sodio_do_limite: 60 },
            bem_estar: 0.91,
            nota: 0.88,
            novidade: false,
          },
        ],
        posicao_escolhida: null,
      },
    },
    atualizado_em: "2026-12-07T10:00:00Z",
  };
}

beforeEach(() => {
  cookieJar.access = "test-access";
  cookieJar.refresh = "test-refresh";
  cookieJar.setCalls = [];
});

afterEach(() => vi.unstubAllGlobals());

describe("planning server actions (BFF -> Django API)", () => {
  it("loads profile and weekly days from the authenticated Django planning endpoints", async () => {
    const fetchMock = vi.fn(async (url: URL, init: RequestInit) => {
      expect(new Headers(init.headers).get("Authorization")).toBe("Bearer test-access");
      if (url.pathname === "/api/planejador/perfil/") {
        return Response.json({ existe: false, perfil: null });
      }
      expect(url.pathname).toBe("/api/planejador/dias/");
      expect(Object.fromEntries(url.searchParams)).toEqual({
        inicio: "2026-12-07",
        fim: "2026-12-13",
      });
      return Response.json({ dias: [makeDay("2026-12-07")] });
    });
    vi.stubGlobal("fetch", fetchMock);

    const result = await loadPlanningWorkspaceAction("2026-12-09");
    expect(result.ok).toBe(true);
    if (result.ok) {
      expect(result.data.perfilEnvelope.existe).toBe(false);
      expect(result.data.semana.inicio).toBe("2026-12-07");
      expect(result.data.semana.fim).toBe("2026-12-13");
      expect(result.data.semana.dias).toHaveLength(1);
    }
  });

  it("saves profile, generates a 7-day week, chooses options, loads substitutes and swaps ingredients", async () => {
    const day = makeDay("2026-12-09");
    const fetchMock = vi.fn(async (url: URL, init: RequestInit) => {
      if (url.pathname === "/api/planejador/perfil/" && init.method === "PUT") {
        return Response.json({
          existe: true,
          perfil: {
            id: "perfil-1",
            versao: 1,
            restricoes_versao: 1,
            sessao_ativa_id: null,
            cadastro: sampleCadastro,
            nao_misturar: [],
            metodo: "anjos",
            avaliacao: {
              status: "ATENDE",
              idade: 30,
              pal_faixa: "Leve",
              pendencias: [],
              bloqueios: [],
              motivos: [],
              avisos: [],
              restricoes_fora_schema: [],
              itens: [],
            },
            entrada: {
              nome: "Ana",
              dados_dri: {
                sexo: "F",
                idade: 30,
                altura_cm: 165,
                peso_kg: 62,
                pal: 1.62,
                metodo: "anjos",
                gestante: false,
                amamentando: false,
              },
              regiao: "Sudeste",
              restricoes: ["alergia_leite"],
              nao_misturar: [],
              nao_gosta: ["jiló"],
              avisos: [],
            },
            metas: {
              energia_dia_kcal: 2050,
              metodo: "anjos",
              refeicoes: ["cafe_da_manha", "almoco", "lanche", "jantar"],
              avisos_metas: [],
              metas_refeicoes: {},
            },
            atualizado_em: "2026-12-07T10:00:00Z",
          },
        });
      }
      if (url.pathname === "/api/planejador/dias/gerar/" && init.method === "POST") {
        return Response.json({
          dias: Array.from({ length: 7 }, (_, i) =>
            makeDay(`2026-12-${String(7 + i).padStart(2, "0")}`),
          ),
        });
      }
      if (url.pathname === "/api/planejador/dias/2026-12-09/escolher/" && init.method === "POST") {
        return Response.json({
          dia: {
            ...day,
            versao: 2,
            refeicoes: {
              ...day.refeicoes,
              almoco: { ...day.refeicoes.almoco!, posicao_escolhida: 0 },
            },
          },
        });
      }
      if (
        url.pathname === "/api/planejador/dias/2026-12-09/substitutos/" &&
        init.method === "POST"
      ) {
        return Response.json({
          original: {
            grupo: "proteina",
            codigo: "C0001A",
            alimento: "Frango grelhado",
            gramas: 120,
            porcao_tipica_g: 100,
            subtipo: "ave",
          },
          gaveta_no_mapa: null,
          substitutos: [
            {
              codigo: "C0002B",
              nome: "Ovo cozido",
              motivo: "Próximo no mapa",
              distancia_no_mapa: 0.2,
              por_100g: { energia_kcal: 146 },
              comum: true,
              gramas: 130,
              bem_estar_depois: 0.9,
            },
          ],
          barrados_pela_trava: 1,
        });
      }
      if (url.pathname === "/api/planejador/dias/2026-12-09/trocar/" && init.method === "POST") {
        return Response.json({
          dia: { ...day, versao: 3 },
        });
      }
      throw new Error(`Unexpected request: ${init.method} ${url.pathname}`);
    });
    vi.stubGlobal("fetch", fetchMock);

    const saved = await saveProfileAction({
      cadastro: sampleCadastro,
      nao_misturar: [],
      metodo: "anjos",
    });
    expect(saved.ok).toBe(true);

    const week = await generateWeekAction({
      data_inicio: "2026-12-07",
      quantidade_dias: 7,
      politica: "bandit",
    });
    expect(week.ok).toBe(true);
    if (week.ok) expect(week.data.dias).toHaveLength(7);

    const chosen = await chooseMealOptionAction({
      data: "2026-12-09",
      versao: 1,
      refeicao: "almoco",
      posicao: 0,
    });
    expect(chosen.ok).toBe(true);
    if (chosen.ok) expect(chosen.data.versao).toBe(2);

    const subs = await loadSubstitutesAction({
      data: "2026-12-09",
      refeicao: "almoco",
      posicao: 0,
      grupo: "proteina",
      n: 5,
    });
    expect(subs.ok).toBe(true);
    if (subs.ok) expect(subs.data.substitutos[0]?.codigo).toBe("C0002B");

    const swapped = await swapIngredientAction({
      data: "2026-12-09",
      versao: 2,
      refeicao: "almoco",
      posicao: 0,
      grupo: "proteina",
      codigo_novo: "C0002B",
    });
    expect(swapped.ok).toBe(true);
    if (swapped.ok) expect(swapped.data.versao).toBe(3);
  });

  it("refreshes JWT once on 401 and maps 409/429/503 errors cleanly", async () => {
    const freshJwt = `hdr.${Buffer.from(JSON.stringify({ user_id: 1 })).toString("base64url")}.sig`;
    let attempts = 0;
    const fetchMock = vi.fn(async (url: URL, init: RequestInit) => {
      if (url.pathname === "/api/token/refresh/") {
        return Response.json({ access: freshJwt, refresh: "fresh-refresh" });
      }
      if (url.pathname === "/api/usuarios/1/") {
        return Response.json({ username: "ana" });
      }
      if (url.pathname === "/api/planejador/dias/2026-12-09/escolher/") {
        attempts += 1;
        if (attempts === 1) return Response.json({ code: "not_authenticated" }, { status: 401 });
        expect(new Headers(init.headers).get("Authorization")).toBe(`Bearer ${freshJwt}`);
        return Response.json({ code: "conflict" }, { status: 409 });
      }
      if (url.pathname === "/api/planejador/dias/gerar/") {
        return Response.json({ code: "throttled" }, { status: 429 });
      }
      if (url.pathname === "/api/planejador/perfil/") {
        return Response.json({ code: "service_unavailable" }, { status: 503 });
      }
      throw new Error(`Unexpected: ${url.pathname}`);
    });
    vi.stubGlobal("fetch", fetchMock);

    const conflict = await chooseMealOptionAction({
      data: "2026-12-09",
      versao: 1,
      refeicao: "almoco",
      posicao: 0,
    });
    expect(conflict).toMatchObject({ ok: false, code: "conflict" });
    expect(cookieJar.setCalls.some((c) => c.value === freshJwt)).toBe(true);

    const throttled = await generateWeekAction({
      data_inicio: "2026-12-07",
      quantidade_dias: 7,
      politica: "bandit",
    });
    expect(throttled).toMatchObject({ ok: false, code: "throttled" });

    const unavailable = await saveProfileAction({
      cadastro: sampleCadastro,
      nao_misturar: [],
      metodo: "anjos",
    });
    expect(unavailable).toMatchObject({ ok: false, code: "unavailable" });
  });
});
