import { spawnSync } from "node:child_process";

import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const cookieJar = vi.hoisted(() => ({
  access: "real-agent-access",
  refresh: "real-agent-refresh",
}));

vi.mock("server-only", () => ({}));
vi.mock("next/headers", () => ({
  cookies: async () => ({
    get: (name: string) => {
      if (name === "ratatouille_access") return { value: cookieJar.access };
      if (name === "ratatouille_refresh") return { value: cookieJar.refresh };
      return undefined;
    },
    set: () => {},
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
import { PlanningHome } from "@/features/planning/components/pages/planning-home";
import { PlanningWorkspace } from "@/features/planning/components/pages/planning-workspace";
import {
  avaliarCadastroLocal,
  emptyCadastroForm,
} from "@/features/planning/model/guardian-preview";
import type {
  CadastroForm,
  PerfilEnvelope,
  PlanejamentoDiario,
  ResultadoSubstitutos,
} from "@/server/domain/planning/planning-types";

interface RealAgentBundle {
  perfil3Vegano: PerfilEnvelope;
  perfil5SemLactose: PerfilEnvelope;
  dia3Vegano: PlanejamentoDiario;
  dia5SemLactose: PlanejamentoDiario;
  dia5Escolhido: PlanejamentoDiario;
  substitutos: ResultadoSubstitutos;
  dia5Trocado: PlanejamentoDiario;
  chosenMeal: "cafe_da_manha" | "lanche_da_manha" | "almoco" | "lanche_da_tarde" | "jantar";
  swapGroup: "proteina" | "carboidrato" | "leguminosa" | "legumes" | "fruta";
  swapCode: string;
  swapFoodName: string;
}

function hasRealPlanejadorPython(): boolean {
  const probe = spawnSync(
    "python",
    ["-c", "import ratatouille_agents.agents.planejador, jsonschema, pandas"],
    { encoding: "utf-8", timeout: 10000 },
  );
  return probe.status === 0;
}

function buildRealAgentBundle(
  cadastro3Vegano: CadastroForm,
  entrada3Vegano: unknown,
  cadastro5SemLactose: CadastroForm,
  entrada5SemLactose: unknown,
): RealAgentBundle {
  const script = `
import json, sys
from datetime import date
from ratatouille_agents.agents.planejador import Planejador, ExecutorPlanejador
from ratatouille_agents.agents.planejador.agent import metas_da_entrada
from ratatouille_agents.agents.planejador.executor import validar_entrada_planejador
from ratatouille_agents.agents.planejador.serializacao import para_json
from ratatouille_agents.agents.planejador.tools.regras_nutricionais.classificador_alimentos import GRUPOS_REFEICAO

payload = json.loads(sys.stdin.read())
c3, e3 = payload["cadastro3"], payload["entrada3"]
c5, e5 = payload["cadastro5"], payload["entrada5"]

validar_entrada_planejador(e3)
validar_entrada_planejador(e5)

def build_metas(entrada):
    brutas = metas_da_entrada(entrada)
    return {
        "energia_dia_kcal": brutas["dia"]["energia_kcal"],
        "metodo": brutas["metodo"],
        "refeicoes": [r for r in GRUPOS_REFEICAO if r in brutas["refeicoes"]],
        "avisos_metas": brutas.get("avisos", []),
        "metas_refeicoes": brutas["refeicoes"],
    }

def build_perfil(pid, versao, r_versao, cadastro, entrada, avaliacao):
    return {
        "existe": True,
        "perfil": {
            "id": pid,
            "versao": versao,
            "restricoes_versao": r_versao,
            "sessao_ativa_id": "sessao-real-1",
            "cadastro": cadastro,
            "nao_misturar": entrada.get("nao_misturar", []),
            "metodo": entrada["dados_dri"]["metodo"],
            "avaliacao": avaliacao,
            "entrada": entrada,
            "metas": build_metas(entrada),
            "atualizado_em": "2026-12-07T12:00:00Z",
        },
    }

def serialize_day(did, data_iso, versao, perfil_versao, precisa_rev, regiao, metodo, raw_dia):
    refeicoes = {
        k: {**v, "posicao_escolhida": v.get("posicao_escolhida", None)}
        for k, v in raw_dia["refeicoes"].items()
    }
    return {
        "id": did,
        "data": data_iso,
        "versao": versao,
        "perfil_versao": perfil_versao,
        "precisa_revalidacao": precisa_rev,
        "regiao": regiao,
        "energia_dia_kcal": raw_dia["energia_dia_kcal"],
        "metodo_energia": metodo,
        "avisos": raw_dia["avisos"],
        "avisos_metas": raw_dia["avisos_metas"],
        "refeicoes": refeicoes,
        "atualizado_em": "2026-12-07T12:00:00Z",
    }

p3 = Planejador.da_entrada(e3, data=date(2026, 12, 7), chave_pessoa="titular-web")
raw3 = p3.dia(politica="fixa")

p5 = Planejador.da_entrada(e5, data=date(2026, 12, 7), chave_pessoa="titular-web")
raw5 = p5.dia(politica="bandit")
exec5 = ExecutorPlanejador(p5)

chosen_meal = "lanche_da_manha"
exec5.executar("escolher", {"refeicao": chosen_meal, "posicao": 0})
raw5_chosen = json.loads(para_json(raw5))
raw5_chosen["refeicoes"][chosen_meal]["posicao_escolhida"] = 0

grupo_map = {
    "Proteína": "proteina",
    "Carboidrato": "carboidrato",
    "Leguminosa": "leguminosa",
    "Legumes": "legumes",
    "Fruta": "fruta",
}
first_item = raw5["refeicoes"][chosen_meal]["opcoes"][0]["itens"][0]
swap_group = grupo_map[first_item["grupo"]]
subs = exec5.executar(
    "substitutos",
    {"refeicao": chosen_meal, "posicao": 0, "grupo": swap_group, "n": 3},
)
swap_code = subs["substitutos"][0]["codigo"]
swap_name = subs["substitutos"][0]["nome"]
nova_opcao = exec5.executar(
    "trocar",
    {"refeicao": chosen_meal, "posicao": 0, "grupo": swap_group, "codigo_novo": swap_code},
)
raw5_swapped = json.loads(para_json(raw5_chosen))
raw5_swapped["refeicoes"][chosen_meal]["opcoes"][0] = nova_opcao

out = {
    "perfil3Vegano": build_perfil("p-3", 1, 1, c3, e3, payload["avaliacao3"]),
    "perfil5SemLactose": build_perfil("p-5", 2, 2, c5, e5, payload["avaliacao5"]),
    "dia3Vegano": serialize_day("d-3", "2026-12-07", 1, 1, False, e3["regiao"], e3["dados_dri"]["metodo"], raw3),
    "dia5SemLactose": serialize_day("d-5", "2026-12-07", 1, 2, False, e5["regiao"], e5["dados_dri"]["metodo"], raw5),
    "dia5Escolhido": serialize_day("d-5", "2026-12-07", 2, 2, False, e5["regiao"], e5["dados_dri"]["metodo"], raw5_chosen),
    "substitutos": subs,
    "dia5Trocado": serialize_day("d-5", "2026-12-07", 3, 2, False, e5["regiao"], e5["dados_dri"]["metodo"], raw5_swapped),
    "chosenMeal": chosen_meal,
    "swapGroup": swap_group,
    "swapCode": swap_code,
    "swapFoodName": swap_name,
}
sys.stdout.write(para_json(out))
`;

  const eval3 = avaliarCadastroLocal(cadastro3Vegano, [], "anjos", "2026-12-07");
  const eval5 = avaliarCadastroLocal(cadastro5SemLactose, [], "anjos", "2026-12-07");
  const avaliacao3 = {
    status: eval3.status,
    idade: eval3.idade,
    pal_faixa: eval3.pal_faixa,
    pendencias: eval3.pendencias,
    bloqueios: eval3.bloqueios,
    motivos: eval3.motivos,
    avisos: eval3.avisos,
    restricoes_fora_schema: eval3.restricoes_fora_schema,
    itens: eval3.itens,
  };
  const avaliacao5 = {
    status: eval5.status,
    idade: eval5.idade,
    pal_faixa: eval5.pal_faixa,
    pendencias: eval5.pendencias,
    bloqueios: eval5.bloqueios,
    motivos: eval5.motivos,
    avisos: eval5.avisos,
    restricoes_fora_schema: eval5.restricoes_fora_schema,
    itens: eval5.itens,
  };

  const proc = spawnSync("python", ["-c", script], {
    input: JSON.stringify({
      cadastro3: cadastro3Vegano,
      entrada3: entrada3Vegano,
      avaliacao3,
      cadastro5: cadastro5SemLactose,
      entrada5: entrada5SemLactose,
      avaliacao5,
    }),
    encoding: "utf-8",
    timeout: 45000,
    maxBuffer: 10 * 1024 * 1024,
  });

  if (proc.status !== 0) {
    throw new Error(`Python Planejador failed (${proc.status}): ${proc.stderr || proc.stdout}`);
  }
  return JSON.parse(proc.stdout) as RealAgentBundle;
}

const pythonAvailable = hasRealPlanejadorPython();

beforeEach(() => {
  vi.stubGlobal(
    "ResizeObserver",
    class ResizeObserver {
      observe() {}
      unobserve() {}
      disconnect() {}
    },
  );
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe.skipIf(!pythonAvailable)(
  "apps/web <-> real ratatouille_agents.agents.planejador contract & quality",
  () => {
    it("validates web Guardian output against real Python JSON Schema and parses real 3-meal vegan (with B12 & sem_opcoes_seguras) and 5-meal Planejador outputs end-to-end", async () => {
      const cadastro3Vegano: CadastroForm = {
        ...emptyCadastroForm(),
        nome: "Ana",
        pronome: "ela/dela",
        data_nascimento: "1996-05-10",
        regiao: "Sudeste",
        altura: 1.65,
        peso: 62,
        sexo: "F",
        pal: 1.62,
        estilo_alimentar: "vegana",
        alergias: ["amendoim"],
        refeicoes: ["cafe", "almoco", "jantar"],
        nao_gosta: "jiló",
      };
      const preview3 = avaliarCadastroLocal(cadastro3Vegano, [], "anjos", "2026-12-07");
      expect(preview3.status).toBe("ATENDE");
      expect(preview3.entrada).not.toBeNull();

      const cadastro5SemLactose: CadastroForm = {
        ...cadastro3Vegano,
        estilo_alimentar: "onivora",
        intolerancias: ["lactose"],
        alergias: ["amendoim"],
        refeicoes: ["cafe", "lanche_manha", "almoco", "lanche_tarde", "jantar"],
        nao_gosta: "quiabo",
      };
      const preview5 = avaliarCadastroLocal(cadastro5SemLactose, [], "anjos", "2026-12-07");
      expect(preview5.status).toBe("ATENDE");
      expect(preview5.entrada).not.toBeNull();

      const bundle = buildRealAgentBundle(
        cadastro3Vegano,
        preview3.entrada,
        cadastro5SemLactose,
        preview5.entrada,
      );

      let currentProfile = bundle.perfil3Vegano;
      let currentDay = bundle.dia3Vegano;

      vi.stubGlobal(
        "fetch",
        vi.fn(async (url: URL, init: RequestInit) => {
          if (
            url.pathname === "/api/planejador/perfil/" &&
            (!init.method || init.method === "GET")
          ) {
            return Response.json(currentProfile);
          }
          if (url.pathname === "/api/planejador/perfil/" && init.method === "PUT") {
            currentProfile = bundle.perfil5SemLactose;
            return Response.json(currentProfile);
          }
          if (url.pathname === "/api/planejador/dias/" && (!init.method || init.method === "GET")) {
            return Response.json({ dias: [currentDay] });
          }
          if (url.pathname === "/api/planejador/dias/gerar/" && init.method === "POST") {
            currentDay = bundle.dia5SemLactose;
            return Response.json({ dias: [currentDay] });
          }
          if (url.pathname === "/api/planejador/dias/2026-12-07/escolher/") {
            currentDay = bundle.dia5Escolhido;
            return Response.json({ dia: currentDay });
          }
          if (url.pathname === "/api/planejador/dias/2026-12-07/substitutos/") {
            return Response.json(bundle.substitutos);
          }
          if (url.pathname === "/api/planejador/dias/2026-12-07/trocar/") {
            currentDay = bundle.dia5Trocado;
            return Response.json({ dia: currentDay });
          }
          throw new Error(`Unexpected HTTP call: ${init.method} ${url.pathname}`);
        }),
      );

      const initial3 = await loadPlanningWorkspaceAction("2026-12-07");
      expect(initial3.ok).toBe(true);
      if (!initial3.ok) return;
      const veganDay = initial3.data.semana.dias[0]!;
      expect(Object.keys(veganDay.refeicoes)).toEqual(["cafe_da_manha", "almoco", "jantar"]);
      expect(veganDay.avisos_metas.some((a) => a.includes("B12"))).toBe(true);

      for (const meal of Object.values(veganDay.refeicoes)) {
        for (const option of meal?.opcoes ?? []) {
          for (const item of option.itens) {
            expect(item.alimento.toLowerCase()).not.toContain("jiló");
            expect(item.alimento.toLowerCase()).not.toContain("amendoim");
          }
        }
      }

      const veganWorkspaceView = render(
        <PlanningWorkspace initialData={{ ok: true, data: initial3.data }} />,
      );
      expect(screen.getByText(/vitamina B12/i)).toBeInTheDocument();
      veganWorkspaceView.unmount();

      const saved5 = await saveProfileAction({
        cadastro: cadastro5SemLactose,
        nao_misturar: [],
        metodo: "anjos",
        versao: 1,
      });
      expect(saved5.ok).toBe(true);

      const week5 = await generateWeekAction({
        data_inicio: "2026-12-07",
        quantidade_dias: 1,
        politica: "bandit",
      });
      expect(week5.ok).toBe(true);
      if (!week5.ok) return;

      const fiveMealDay = week5.data.dias[0]!;
      expect(Object.keys(fiveMealDay.refeicoes)).toEqual([
        "cafe_da_manha",
        "lanche_da_manha",
        "almoco",
        "lanche_da_tarde",
        "jantar",
      ]);

      const almocoOpt = fiveMealDay.refeicoes.almoco?.opcoes[0];
      expect(almocoOpt).toBeDefined();
      expect(typeof almocoOpt?.totais.ferro_mg).toBe("number");
      expect(typeof almocoOpt?.totais.vit_b12_mcg).toBe("number");

      for (const meal of Object.values(fiveMealDay.refeicoes)) {
        for (const option of meal?.opcoes ?? []) {
          for (const item of option.itens) {
            expect(item.alimento.toLowerCase()).not.toContain("amendoim");
            expect(item.alimento.toLowerCase()).not.toContain("quiabo");
          }
        }
      }

      const chosen = await chooseMealOptionAction({
        data: "2026-12-07",
        versao: 1,
        refeicao: bundle.chosenMeal,
        posicao: 0,
      });
      expect(chosen.ok).toBe(true);
      if (chosen.ok) {
        expect(chosen.data.refeicoes[bundle.chosenMeal]?.posicao_escolhida).toBe(0);
      }

      const subs = await loadSubstitutesAction({
        data: "2026-12-07",
        refeicao: bundle.chosenMeal,
        posicao: 0,
        grupo: bundle.swapGroup,
        n: 3,
      });
      expect(subs.ok).toBe(true);
      if (subs.ok) {
        expect(subs.data.substitutos.length).toBeGreaterThan(0);
        for (const candidate of subs.data.substitutos) {
          expect(candidate.nome.toLowerCase()).not.toContain("amendoim");
          expect(candidate.nome.toLowerCase()).not.toContain("quiabo");
        }
      }

      const swapped = await swapIngredientAction({
        data: "2026-12-07",
        versao: 2,
        refeicao: bundle.chosenMeal,
        posicao: 0,
        grupo: bundle.swapGroup,
        codigo_novo: bundle.swapCode,
      });
      expect(swapped.ok).toBe(true);
      if (!swapped.ok) return;

      const swappedItems = swapped.data.refeicoes[bundle.chosenMeal]?.opcoes[0]?.itens ?? [];
      expect(swappedItems.some((item) => item.codigo === bundle.swapCode)).toBe(true);

      const workspacePayload = {
        perfilEnvelope: bundle.perfil5SemLactose,
        semana: { inicio: "2026-12-07", fim: "2026-12-13", dias: [swapped.data] },
      };

      const { unmount } = render(
        <PlanningWorkspace initialData={{ ok: true, data: workspacePayload }} />,
      );
      expect(screen.getByRole("heading", { name: "Café da manhã" })).toBeInTheDocument();
      expect(screen.getByRole("heading", { name: "Lanche da manhã" })).toBeInTheDocument();
      expect(screen.getByRole("heading", { name: "Almoço" })).toBeInTheDocument();
      expect(screen.getByRole("heading", { name: "Lanche da tarde" })).toBeInTheDocument();
      expect(screen.getByRole("heading", { name: "Jantar" })).toBeInTheDocument();
      expect(screen.getAllByText(/Ferro:/).length).toBeGreaterThan(0);
      expect(screen.getByText(bundle.swapFoodName)).toBeInTheDocument();
      unmount();

      render(
        <PlanningHome
          initialData={{ ok: true, data: workspacePayload }}
          username="Ana"
          today="2026-12-07"
        />,
      );
      expect(screen.getByRole("rowheader", { name: "Lanche da manhã" })).toBeInTheDocument();
      expect(screen.getByRole("rowheader", { name: "Lanche da tarde" })).toBeInTheDocument();
    }, 45000);
  },
);
