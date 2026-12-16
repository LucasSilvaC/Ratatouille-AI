import { createServer } from "node:http";

const today = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Sao_Paulo" }).format(
  new Date(),
);
const sessionId = "f9b9ab24-915c-4cf7-8088-bc9fdf0e11a1";
const mealKeys = ["cafe_da_manha", "almoco", "jantar"];
const fonte = {
  documento: "Política alimentar de teste",
  pagina: 2,
  trecho: "Evidência bibliográfica de teste.",
};
let state;

function makeDay(date) {
  return {
    id: `day-${date}`,
    data: date,
    versao: 1,
    perfil_versao: 1,
    precisa_revalidacao: false,
    regiao: "Sudeste",
    energia_dia_kcal: 2000,
    metodo_energia: "anjos",
    avisos: [],
    avisos_metas: [],
    atualizado_em: null,
    refeicoes: Object.fromEntries(
      mealKeys.map((key) => [
        key,
        {
          refeicao: key,
          metas: { energia_kcal: 660, proteina_g: 30, fibra_g: 8, sodio_mg_max: 600 },
          avaliacao: {},
          sem_opcoes_seguras: false,
          posicao_escolhida: null,
          opcoes: [
            {
              itens: [
                {
                  grupo: "fruta",
                  codigo: "fruta-1",
                  alimento: "Maçã",
                  gramas: 100,
                  porcao_tipica_g: 100,
                  subtipo: "",
                  novidade: false,
                },
              ],
              totais: {
                energia_kcal: 660,
                proteina_g: 30,
                carboidrato_g: 80,
                gordura_g: 20,
                fibra_g: 8,
                sodio_mg: 400,
              },
              percentual_da_meta: { energia: 100, proteina: 100, fibra: 100, sodio_do_limite: 60 },
              bem_estar: 1,
              nota: 1,
              novidade: false,
            },
          ],
        },
      ]),
    ),
  };
}

function reset() {
  const cadastro = {
    nome: "Ana",
    pronome: "",
    data_nascimento: "1996-05-10",
    regiao: "Sudeste",
    altura: 1.65,
    peso: 62,
    sexo: "F",
    gestante: false,
    amamentando: false,
    pal: 1.55,
    estilo_alimentar: "onivora",
    alergias: ["leite"],
    alergia_outra: "",
    intolerancias: [],
    intolerancia_outra: "",
    condicoes_saude: [],
    refeicoes: ["cafe", "almoco", "jantar"],
    nao_gosta: "",
  };
  const provenance = {
    tipo: "regra_deterministica",
    referencia: "Exclusão de leite",
    versao: "teste-1",
  };
  const profile = {
    id: "profile-test",
    versao: 1,
    restricoes_versao: 1,
    sessao_ativa_id: sessionId,
    cadastro,
    nao_misturar: [],
    metodo: "anjos",
    avaliacao: {
      status: "PARCIAL",
      status_guardiao: "COM_CUIDADOS",
      idade: 30,
      pal_faixa: "Leve",
      pendencias: [],
      bloqueios: [],
      motivos: ["Planejamento permitido com os cuidados registrados no Django."],
      avisos: ["Verifique rótulos e preparo."],
      restricoes_fora_schema: [],
      itens: [],
      guardiao: {
        status_atendimento: "COM_CUIDADOS",
        justificativa: { resumo: "Cuidados preservados.", fontes: [fonte] },
        restricoes: [{ identificador: "alergia_leite", proveniencia: provenance }],
        ingredientes_excluidos: [],
        regras_operacionais: [],
        respostas_nutripedia: [],
        orientacoes_seguranca: [],
        alertas: [],
        pendencias: [],
      },
    },
    entrada: {
      dados_dri: {
        sexo: "F",
        idade: 30,
        altura_cm: 165,
        peso_kg: 62,
        metodo: "anjos",
        gestante: false,
        amamentando: false,
      },
      regiao: "Sudeste",
      restricoes: ["alergia_leite"],
      nao_misturar: [],
      nao_gosta: [],
      avisos: [],
      refeicoes: mealKeys,
    },
    metas: null,
    atualizado_em: null,
  };
  state = {
    profile,
    days: [makeDay(today)],
    sessionVersion: 7,
    mutations: 0,
    generations: 0,
    preferences: {
      evitar: [
        {
          termo: "leite",
          origem: "guardiao",
          motivo: "Alergia declarada",
          fonte: "Política de teste",
        },
      ],
      ver_menos: [],
      criterios_excluidos: [],
    },
  };
}

reset();
const server = createServer(async (request, response) => {
  const url = new URL(request.url, "http://127.0.0.1:8101");
  const chunks = [];
  for await (const chunk of request) chunks.push(chunk);
  const body = chunks.length ? JSON.parse(Buffer.concat(chunks).toString("utf8")) : {};
  const send = (payload, status = 200) => {
    response.writeHead(status, { "Content-Type": "application/json", "Cache-Control": "no-store" });
    response.end(JSON.stringify(payload));
  };
  if (url.pathname === "/__test__/reset") {
    reset();
    return send({ ok: true });
  }
  if (url.pathname === "/__test__/state") return send(state);
  if (url.pathname === "/__health") return send({ ok: true });
  if (url.pathname === "/api/usuarios/1/") return send({ username: "ana", nome: "Ana" });
  if (url.pathname === "/api/planejador/perfil/") {
    if (request.method === "PUT") {
      state.profile.cadastro = body.cadastro;
      state.profile.nao_misturar = body.nao_misturar;
      state.profile.versao += 1;
    }
    return send({ existe: true, perfil: state.profile });
  }
  if (url.pathname === "/api/planejador/dias/")
    return send({
      dias: state.days.filter(
        (day) =>
          day.data >= url.searchParams.get("inicio") && day.data <= url.searchParams.get("fim"),
      ),
    });
  if (url.pathname === "/api/planejador/dias/gerar/") {
    state.generations += 1;
    const generated = Array.from({ length: body.quantidade_dias }, (_, index) => {
      const date = new Date(`${body.data_inicio}T12:00:00Z`);
      date.setUTCDate(date.getUTCDate() + index);
      return makeDay(date.toISOString().slice(0, 10));
    });
    const merged = new Map(state.days.map((day) => [day.data, day]));
    generated.forEach((day) => merged.set(day.data, day));
    state.days = [...merged.values()];
    return send({ dias: generated });
  }
  const foodOperation = url.pathname.match(
    /^\/api\/planejador\/dias\/(\d{4}-\d{2}-\d{2})\/(substitutos|trocar)\/$/,
  );
  if (foodOperation) {
    const day = state.days.find((item) => item.data === foodOperation[1]);
    if (!day) return send({ code: "not_found" }, 404);
    if (day.precisa_revalidacao) return send({ code: "conflict" }, 409);
    const option = day.refeicoes[body.refeicao]?.opcoes[body.posicao];
    const original = option?.itens.find((item) => item.grupo === body.grupo);
    if (!original) return send({ code: "invalid_input" }, 400);
    const alternatives = [
      { codigo: "banana", nome: "Banana", gramas: 90 },
      { codigo: "pera", nome: "Pera", gramas: 110 },
    ].map((item) => ({
      ...item,
      motivo: "Semelhança nutricional",
      distancia_no_mapa: 0.1,
      por_100g: { energia_kcal: 80 },
      comum: true,
      bem_estar_depois: 0.9,
    }));
    if (foodOperation[2] === "substitutos")
      return send({
        original,
        gaveta_no_mapa: null,
        barrados_pela_trava: 0,
        substitutos: alternatives.slice(0, body.n > 6 ? 2 : 1),
      });
    if (day.versao !== body.versao) return send({ code: "conflict" }, 409);
    const chosen = alternatives.find((item) => item.codigo === body.codigo_novo);
    if (!chosen) return send({ code: "invalid_input" }, 400);
    original.codigo = chosen.codigo;
    original.alimento = chosen.nome;
    original.gramas = chosen.gramas;
    option.totais.energia_kcal = 650;
    day.versao += 1;
    return send({ dia: day });
  }
  if (url.pathname === `/api/planejador/sessoes/${sessionId}/`)
    return send({
      sessao_id: sessionId,
      versao: state.sessionVersion,
      data: today,
      refeicoes: mealKeys,
      energia_dia_kcal: 2000,
      metodo_energia: "anjos",
      avisos: [],
      avisos_metas: [],
    });
  if (url.pathname === `/api/planejador/sessoes/${sessionId}/executar/`) {
    if (body.versao !== state.sessionVersion) return send({ code: "conflict" }, 409);
    let result;
    if (body.ferramenta === "preferencias") result = state.preferences;
    else if (body.ferramenta === "metas_macro")
      result = {
        origem: "padrao",
        faixas_pct: { carboidrato: [45, 65], gordura: [20, 35], proteina: [10, 35] },
        metas_pct: { carboidrato: 50, proteina: 20, gordura: 30 },
        fichas: [],
      };
    else if (["evitar_alimento", "preferir_menos"].includes(body.ferramenta)) {
      state.mutations += 1;
      const termo = body.argumentos.termo;
      if (body.ferramenta === "evitar_alimento") {
        state.preferences.evitar.push({ termo, origem: "conversa", motivo: "Preferência pessoal" });
        state.profile.entrada.ingredientes_excluidos = [
          { identificador: termo, motivo: "Preferência pessoal" },
        ];
      } else state.preferences.ver_menos.push({ termo, nivel: 1 });
      state.days.forEach((day) => {
        day.precisa_revalidacao = true;
      });
      state.profile.versao += 1;
      result = { pedido: { termo }, preferencias: state.preferences };
    } else return send({ code: "invalid_tool" }, 400);
    state.sessionVersion += 1;
    return send({
      sessao_id: sessionId,
      versao: state.sessionVersion,
      resultado: {
        versao: "1",
        ok: true,
        ferramenta: body.ferramenta,
        dados: result,
        avisos: [],
        avisos_metas: [],
        erro: null,
      },
    });
  }
  send({ code: "not_found" }, 404);
});

server.listen(8101, "127.0.0.1", () =>
  process.stdout.write("Planning E2E mock API listening on 8101\n"),
);
process.on("SIGTERM", () => server.close());
process.on("SIGINT", () => server.close());
