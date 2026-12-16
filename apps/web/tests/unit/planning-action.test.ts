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
  applyPlanningPreferenceAction,
  loadPlanningPreferencesAction,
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

  it("supports 5-meal schedules (lanche_da_manha, lanche_da_tarde), micronutrients, day deletion, and rejects unsupported meal combinations", async () => {
    const { deleteDayAction } = await import("@/features/planning/actions/planning.action");
    const invalidMeals = await saveProfileAction({
      cadastro: { ...sampleCadastro, refeicoes: ["cafe", "almoco", "jantar", "ceia"] },
      nao_misturar: [],
      metodo: "anjos",
    });
    expect(invalidMeals).toMatchObject({ ok: false, code: "validation" });

    const fiveMealCadastro: CadastroForm = {
      ...sampleCadastro,
      refeicoes: ["cafe", "lanche_manha", "almoco", "lanche_tarde", "jantar"],
    };
    const fiveMealDay: PlanejamentoDiario = {
      ...makeDay("2026-12-09"),
      avisos_metas: [
        "Numa dieta vegana, a meta de vitamina B12 depende de alimentos fortificados ou de suplemento. Converse com um nutricionista.",
      ],
      refeicoes: {
        ...makeDay("2026-12-09").refeicoes,
        lanche_da_manha: {
          refeicao: "Lanche da manhã",
          metas: {
            energia_kcal: 205,
            proteina_g: 8,
            carboidrato_g: 30,
            gordura_g: 6,
            fibra_g: 3,
            ferro_mg: 1.8,
            vit_b12_mcg: 0.24,
            sodio_mg_max: 240,
          },
          avaliacao: {},
          sem_opcoes_seguras: false,
          opcoes: [
            {
              itens: [
                {
                  grupo: "Carboidrato",
                  codigo: "C0100A",
                  alimento: "Pão integral",
                  gramas: 50,
                  porcao_tipica_g: 50,
                  subtipo: "pao",
                  novidade: false,
                },
              ],
              totais: {
                energia_kcal: 198,
                proteina_g: 8.4,
                carboidrato_g: 29.1,
                gordura_g: 5.2,
                fibra_g: 3.8,
                sodio_mg: 210,
                ferro_mg: 1.6,
                vit_b12_mcg: 0.0,
              },
              percentual_da_meta: {
                energia: 97,
                proteina: 105,
                carboidrato: 97,
                fibra: 127,
                ferro: 89,
                vit_b12: 0,
                sodio_do_limite: 88,
              },
              bem_estar: 0.9,
              nota: 0.87,
              novidade: false,
            },
          ],
          posicao_escolhida: null,
        },
        lanche_da_tarde: {
          refeicao: "Lanche da tarde",
          metas: { energia_kcal: 205, proteina_g: 8, fibra_g: 3, sodio_mg_max: 240 },
          avaliacao: {},
          sem_opcoes_seguras: false,
          opcoes: [],
          posicao_escolhida: null,
        },
      },
    };

    const fetchMock = vi.fn(async (url: URL, init: RequestInit) => {
      if (url.pathname === "/api/planejador/perfil/" && init.method === "PUT") {
        return Response.json({
          existe: true,
          perfil: {
            id: "perfil-5",
            versao: 1,
            restricoes_versao: 1,
            sessao_ativa_id: null,
            cadastro: fiveMealCadastro,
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
              refeicoes: [
                "cafe_da_manha",
                "lanche_da_manha",
                "almoco",
                "lanche_da_tarde",
                "jantar",
              ],
            },
            metas: {
              energia_dia_kcal: 2050,
              metodo: "anjos",
              refeicoes: [
                "cafe_da_manha",
                "lanche_da_manha",
                "almoco",
                "lanche_da_tarde",
                "jantar",
              ],
              avisos_metas: [],
              metas_refeicoes: {},
            },
            atualizado_em: "2026-12-07T10:00:00Z",
          },
        });
      }
      if (url.pathname === "/api/planejador/dias/2026-12-09/escolher/" && init.method === "POST") {
        const body = JSON.parse(String(init.body)) as { refeicao: string; posicao: number };
        expect(body.refeicao).toBe("lanche_da_manha");
        return Response.json({ dia: { ...fiveMealDay, versao: 2 } });
      }
      if (
        url.pathname === "/api/planejador/dias/2026-12-09/substitutos/" &&
        init.method === "POST"
      ) {
        const body = JSON.parse(String(init.body)) as { refeicao: string };
        expect(body.refeicao).toBe("lanche_da_tarde");
        return Response.json({
          original: {
            grupo: "carboidrato",
            codigo: "C0100A",
            alimento: "Pão integral",
            gramas: 50,
            porcao_tipica_g: 50,
            subtipo: "pao",
          },
          gaveta_no_mapa: [1, 2],
          substitutos: [],
          barrados_pela_trava: 0,
        });
      }
      if (url.pathname === "/api/planejador/dias/2026-12-09/trocar/" && init.method === "POST") {
        const body = JSON.parse(String(init.body)) as { refeicao: string };
        expect(body.refeicao).toBe("lanche_da_manha");
        return Response.json({ dia: { ...fiveMealDay, versao: 3 } });
      }
      if (url.pathname === "/api/planejador/dias/2026-12-09/" && init.method === "DELETE") {
        expect(JSON.parse(String(init.body))).toEqual({ versao: 3 });
        return new Response(null, { status: 204 });
      }
      throw new Error(`Unexpected: ${init.method} ${url.pathname}`);
    });
    vi.stubGlobal("fetch", fetchMock);

    const saved = await saveProfileAction({
      cadastro: fiveMealCadastro,
      nao_misturar: [],
      metodo: "anjos",
    });
    expect(saved.ok).toBe(true);
    if (saved.ok) {
      expect(saved.data.perfil?.entrada?.refeicoes).toContain("lanche_da_manha");
      expect(saved.data.perfil?.metas?.refeicoes).toContain("lanche_da_tarde");
    }

    const chosen = await chooseMealOptionAction({
      data: "2026-12-09",
      versao: 1,
      refeicao: "lanche_da_manha",
      posicao: 0,
    });
    expect(chosen.ok).toBe(true);
    if (chosen.ok) {
      const snack = chosen.data.refeicoes.lanche_da_manha;
      expect(snack?.metas.ferro_mg).toBe(1.8);
      expect(snack?.opcoes[0]?.totais.ferro_mg).toBe(1.6);
      expect(snack?.opcoes[0]?.percentual_da_meta.ferro).toBe(89);
    }

    const subs = await loadSubstitutesAction({
      data: "2026-12-09",
      refeicao: "lanche_da_tarde",
      posicao: 0,
      grupo: "carboidrato",
    });
    expect(subs.ok).toBe(true);

    const swapped = await swapIngredientAction({
      data: "2026-12-09",
      versao: 2,
      refeicao: "lanche_da_manha",
      posicao: 0,
      grupo: "carboidrato",
      codigo_novo: "C0101B",
    });
    expect(swapped.ok).toBe(true);

    const deleted = await deleteDayAction("2026-12-09", 3);
    expect(deleted).toEqual({ ok: true, data: undefined });
  });
});

describe("persisted planning preferences", () => {
  const sessaoId = "41b774db-3ade-4016-8bd0-ae4285efa890";
  const preferencias = {
    evitar: [],
    ver_menos: [{ termo: "abobrinha", nivel: 1 }],
    criterios_excluidos: [],
  };
  const metas = {
    origem: "padrao",
    faixas_pct: { carboidrato: [45, 65], gordura: [20, 30], proteina: [10, 35] },
    metas_pct: { carboidrato: 60, proteina: 15, gordura: 25 },
    fichas: [],
  };

  function activeProfile(activeId: string | null = sessaoId) {
    return {
      existe: true,
      perfil: {
        id: "perfil-1",
        versao: 2,
        restricoes_versao: 1,
        sessao_ativa_id: activeId,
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
        entrada: null,
        metas: null,
        atualizado_em: null,
      },
    };
  }

  it("uses the active session current version for sequential preference and macro queries", async () => {
    let versao = 7;
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: URL, init: RequestInit) => {
        if (url.pathname.endsWith("perfil/")) return Response.json(activeProfile());
        if (init.method === "GET")
          return Response.json({
            sessao_id: sessaoId,
            versao,
            data: "2026-12-14",
            refeicoes: ["almoco"],
            energia_dia_kcal: 2000,
            metodo_energia: "anjos",
            avisos: [],
            avisos_metas: [],
          });
        const body = JSON.parse(String(init.body)) as {
          versao: number;
          ferramenta: string;
          argumentos: object;
        };
        expect(body.versao).toBe(versao);
        expect(body.argumentos).toEqual({});
        versao += 1;
        return Response.json({
          sessao_id: sessaoId,
          versao,
          resultado: {
            versao: "1",
            ok: true,
            ferramenta: body.ferramenta,
            dados: body.ferramenta === "preferencias" ? preferencias : metas,
            avisos: [],
            avisos_metas: [],
            erro: null,
          },
        });
      }),
    );
    const result = await loadPlanningPreferencesAction(sessaoId);
    expect(result).toMatchObject({
      ok: true,
      data: { sessao: { versao: 9, data: "2026-12-14" }, preferencias, metas },
    });
  });

  it("applies only a deterministic preference using the reviewed version and preserves Guardian veto provenance", async () => {
    const veto = {
      termo: "leite",
      origem: "guardiao",
      motivo: "alergia",
      fonte: "política versionada",
    };
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: URL, init: RequestInit) => {
        if (url.pathname.endsWith("perfil/")) return Response.json(activeProfile());
        expect(url.pathname).toBe(`/api/planejador/sessoes/${sessaoId}/executar/`);
        expect(new Headers(init.headers).get("Authorization")).toBe("Bearer test-access");
        expect(JSON.parse(String(init.body))).toEqual({
          versao: 9,
          ferramenta: "preferir_menos",
          argumentos: { termo: "leite" },
        });
        return Response.json({
          sessao_id: sessaoId,
          versao: 10,
          resultado: {
            versao: "1",
            ok: true,
            ferramenta: "preferir_menos",
            dados: {
              pedido: { termo: "leite", nivel: 0, ja_evitado: true },
              preferencias: { ...preferencias, evitar: [veto] },
            },
            avisos: [],
            avisos_metas: [],
            erro: null,
          },
        });
      }),
    );
    const result = await applyPlanningPreferenceAction({
      sessaoId,
      versao: 9,
      ferramenta: "preferir_menos",
      termo: "leite",
    });
    expect(result).toMatchObject({
      ok: true,
      data: { versao: 10, preferencias: { evitar: [veto] }, pedido: { ja_evitado: true } },
    });
  });

  it("requires a new review if generation changes the active session during the mutation", async () => {
    let applied = false;
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: URL) => {
        if (url.pathname.endsWith("perfil/"))
          return Response.json(activeProfile(applied ? null : sessaoId));
        applied = true;
        return Response.json({
          sessao_id: sessaoId,
          versao: 10,
          resultado: {
            versao: "1",
            ok: true,
            ferramenta: "evitar_alimento",
            dados: { pedido: { termo: "jilo" }, preferencias },
            avisos: [],
            avisos_metas: [],
            erro: null,
          },
        });
      }),
    );
    expect(
      await applyPlanningPreferenceAction({
        sessaoId,
        versao: 9,
        ferramenta: "evitar_alimento",
        termo: "jilo",
      }),
    ).toMatchObject({ ok: false, code: "conflict" });
  });

  it("rejects inactive sessions before a mutation and validates the allowed tools on the server", async () => {
    const fetchMock = vi.fn(async () => Response.json(activeProfile(null)));
    vi.stubGlobal("fetch", fetchMock);
    expect(
      await applyPlanningPreferenceAction({
        sessaoId,
        versao: 9,
        ferramenta: "evitar_alimento",
        termo: "limão",
      }),
    ).toMatchObject({ ok: false, code: "conflict" });
    expect(fetchMock).toHaveBeenCalledTimes(1);
    const invalidInput = {
      sessaoId,
      versao: 9,
      ferramenta: "evitar_alimento" as const,
      termo: "limão",
      acao_id: "invented",
    };
    expect(await applyPlanningPreferenceAction(invalidInput)).toMatchObject({
      ok: false,
      code: "validation",
    });
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it.each([
    [404, "not_found"],
    [409, "conflict"],
    [429, "throttled"],
    [503, "unavailable"],
  ])("maps session HTTP %s without retrying the mutation", async (status, code) => {
    const fetchMock = vi.fn(async (url: URL) =>
      url.pathname.endsWith("perfil/")
        ? Response.json(activeProfile())
        : Response.json({ code: "session_error" }, { status: Number(status) }),
    );
    vi.stubGlobal("fetch", fetchMock);
    expect(
      await applyPlanningPreferenceAction({
        sessaoId,
        versao: 9,
        ferramenta: "evitar_alimento",
        termo: "limão",
      }),
    ).toMatchObject({ ok: false, code });
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  it("rejects missing authentication without consulting Django", async () => {
    cookieJar.access = "";
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
    expect(await loadPlanningPreferencesAction(sessaoId)).toMatchObject({
      ok: false,
      code: "unauthorized",
    });
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("preserves the saved canonical pending analysis, sources and enforced restrictions from Django", async () => {
    const fonte = { documento: "nutripedia.md", pagina: 2, trecho: "Evidência consultada" };
    const proveniencia = { tipo: "regra_deterministica", referencia: "matriz-v2", versao: "2" };
    const guardiao = {
      status_atendimento: "PENDENTE",
      justificativa: { resumo: "Avaliação de segurança pendente", fontes: [fonte] },
      restricoes: [{ identificador: "alergia_leite", proveniencia }],
      ingredientes_excluidos: [
        { identificador: "leite", relacao: "declarado_diretamente", proveniencia },
      ],
      regras_operacionais: [],
      respostas_nutripedia: [
        {
          categoria: "alergia",
          declaracao: "leite",
          texto: "Consulta informativa",
          modelo: "mock",
          recusou: false,
          citou_fonte: true,
          fontes: [fonte],
          estado_extracao_sugestao: "CONCLUIDA",
          sugestao_politica: {
            estado: "PENDENTE_AVALIACAO",
            politica_sugerida: "ATENDE",
            fundamentacao: "INFERIDA",
            justificativa: "Sugestão requer revisão",
            regras_sugeridas: [
              { descricao: "Regra proposta", fontes: [fonte], restricoes_planejador: [] },
            ],
            fontes: [fonte],
            modelo: "mock",
          },
        },
      ],
      orientacoes_seguranca: [],
      alertas: [],
      pendencias: [
        {
          tipo: "ANALISE_SEGURANCA",
          estado: "ABERTA",
          descricao: "Aguardar revisão",
          campo: "alergias",
          pergunta: null,
          rodada: null,
          resposta: null,
        },
      ],
    };
    const envelope = activeProfile();
    const avaliacao = {
      ...envelope.perfil.avaliacao,
      status: "BLOQUEIA",
      status_guardiao: "PENDENTE",
      guardiao,
    };
    const entrada = {
      dados_dri: {
        sexo: "F",
        idade: 30,
        altura_cm: 165,
        peso_kg: 62,
        metodo: "anjos",
        gestante: false,
        amamentando: false,
      },
      regiao: "Brasil",
      restricoes: ["alergia_leite"],
      nao_misturar: [],
      nao_gosta: [],
      avisos: [],
      ingredientes_excluidos: [{ identificador: "leite", proveniencia }],
      criterios_excluidos: [{ criterio: "frituras", motivo: "política", fonte: "ficha" }],
      faixas_macro: [
        { carboidrato_pct: [45, 60], revisado_por: "equipe", motivo: "política", fonte: "ficha" },
      ],
    };
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        Response.json({ ...envelope, perfil: { ...envelope.perfil, avaliacao, entrada } }),
      ),
    );
    const result = await saveProfileAction({
      cadastro: sampleCadastro,
      nao_misturar: [],
      metodo: "anjos",
    });
    expect(result).toMatchObject({
      ok: true,
      data: { perfil: { avaliacao: { status_guardiao: "PENDENTE", guardiao }, entrada } },
    });
  });
});
