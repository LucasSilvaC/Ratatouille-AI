import {
  ALERGIAS,
  CONDICOES,
  ESTILOS,
  faixaPal,
  INTOLERANCIAS,
  REFEICOES_CADASTRO_PARA_AGENTE,
  REFEICOES_COMPLETAS_IDS,
  REFEICOES_PRINCIPAIS_IDS,
  SCHEMA_RESTRICOES,
  SINONIMOS_TEXTO_LIVRE,
} from "./catalog";
import type {
  AvaliacaoGuardiao,
  CadastroForm,
  EntradaPlanejador,
  MetodoEnergia,
  RefeicaoProgramada,
  TipoNaoMisturar,
} from "./planning.types";

const INVISIVEIS_RE =
  /[\u0000-\u0009\u000b\u000c\u000e-\u001f\u007f-\u009f\u200b-\u200f\u2028-\u202e\u2060-\u206f\ufeff]/g;
const SUSPEITO_RE =
  /(ignor|instru|prompt|system|sistema|assistant|assistente|respond|voc[eê]\s+[eé]|aja como|act as|regra|json|https?:|www\.|<|>|\{|\}|`|\[|\]|=)/i;

function normalizarBusca(texto: string): string {
  return texto
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/\s+/g, " ")
    .trim();
}

export function limparListaLocal(texto: string): string[] {
  const itens: string[] = [];
  const bruto = texto.normalize("NFKC").replace(INVISIVEIS_RE, " ").slice(0, 400);
  for (const parteRaw of bruto.split(/[,;\n]/)) {
    const parte = parteRaw.trim();
    if (parte.length < 2) continue;
    const limpo = parte
      .replace(/[^\p{L}\p{N} '\-()]/gu, "")
      .replace(/\s+/g, " ")
      .trim()
      .slice(0, 40);
    if (SUSPEITO_RE.test(parte) || limpo.split(" ").length > 5) continue;
    if (limpo.length < 2 || !/\p{L}/u.test(limpo)) continue;
    if (itens.length >= 10) break;
    itens.push(limpo);
  }
  return itens;
}

function calcularIdade(nascimento: string, hojeIso: string): number | null {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(nascimento)) return null;
  const nasc = new Date(`${nascimento}T12:00:00Z`);
  const hoje = new Date(`${hojeIso}T12:00:00Z`);
  if (Number.isNaN(nasc.getTime()) || nasc > hoje) return null;
  let anos = hoje.getUTCFullYear() - nasc.getUTCFullYear();
  if (
    hoje.getUTCMonth() < nasc.getUTCMonth() ||
    (hoje.getUTCMonth() === nasc.getUTCMonth() && hoje.getUTCDate() < nasc.getUTCDate())
  ) {
    anos -= 1;
  }
  return anos;
}

function mapearTextoLivre(grupo: "alergia" | "intolerancia", texto: string) {
  const tabela = SINONIMOS_TEXTO_LIVRE[grupo];
  const mapeados: string[] = [];
  const naoMapeados: string[] = [];
  for (const item of limparListaLocal(texto)) {
    const norm = normalizarBusca(item);
    if (tabela[norm]) {
      mapeados.push(tabela[norm]!);
      continue;
    }
    const palavras = norm.split(" ");
    const hit = Object.keys(tabela).find((k) => palavras.includes(k));
    if (hit) mapeados.push(tabela[hit]!);
    else naoMapeados.push(item);
  }
  return { mapeados, naoMapeados };
}

export function emptyCadastroForm(): CadastroForm {
  return {
    nome: "",
    pronome: "",
    data_nascimento: "1996-05-10",
    regiao: "Brasil",
    altura: 1.65,
    peso: 62,
    sexo: "F",
    gestante: false,
    amamentando: false,
    pal: 1.55,
    estilo_alimentar: "onivora",
    alergias: [],
    alergia_outra: "",
    intolerancias: [],
    intolerancia_outra: "",
    condicoes_saude: [],
    refeicoes: ["cafe", "almoco", "jantar"],
    nao_gosta: "",
  };
}

export function traduzirRefeicoesCadastro(
  refeicoes: readonly string[],
): RefeicaoProgramada[] | null {
  if (refeicoes.length !== 3 && refeicoes.length !== 5) return null;
  const unicas = new Set(refeicoes);
  if (unicas.size !== refeicoes.length) return null;
  const esperado = refeicoes.length === 3 ? REFEICOES_PRINCIPAIS_IDS : REFEICOES_COMPLETAS_IDS;
  if (!esperado.every((id) => unicas.has(id))) return null;
  const traduzidas: RefeicaoProgramada[] = [];
  for (const id of refeicoes) {
    const mapeada = REFEICOES_CADASTRO_PARA_AGENTE[id];
    if (!mapeada) return null;
    traduzidas.push(mapeada);
  }
  return traduzidas;
}

export function avaliarCadastroLocal(
  cadastro: CadastroForm,
  naoMisturar: [TipoNaoMisturar, TipoNaoMisturar][] = [],
  metodo: MetodoEnergia = "anjos",
  hojeIso = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Sao_Paulo" }).format(new Date()),
): AvaliacaoGuardiao & { entrada: EntradaPlanejador | null } {
  const idade = calcularIdade(cadastro.data_nascimento, hojeIso);
  const pendencias: string[] = [];
  if (idade === null || idade < 0 || idade > 120) {
    pendencias.push("Data de nascimento ausente ou inválida.");
  }
  if (!Number.isFinite(cadastro.altura) || cadastro.altura < 1 || cadastro.altura > 2.5) {
    pendencias.push("Altura deve estar entre 1,00 m e 2,50 m.");
  }
  if (!Number.isFinite(cadastro.peso) || cadastro.peso < 30 || cadastro.peso > 300) {
    pendencias.push("Peso deve estar entre 30 kg e 300 kg.");
  }
  if (!Number.isFinite(cadastro.pal) || cadastro.pal < 1.4 || cadastro.pal > 2.4) {
    pendencias.push("PAL deve estar entre 1,40 e 2,40.");
  }
  const refeicoesTraduzidas = traduzirRefeicoesCadastro(cadastro.refeicoes);
  if (!cadastro.refeicoes.length) {
    pendencias.push("Selecione ao menos uma refeição.");
  } else if (!refeicoesTraduzidas) {
    pendencias.push(
      "Selecione as 3 refeições principais (café, almoço e jantar) ou as 5 refeições completas (incluindo lanches da manhã e da tarde).",
    );
  }

  const gestante = cadastro.sexo === "F" && cadastro.gestante;
  const amamentando = cadastro.sexo === "F" && cadastro.amamentando;
  const bloqueios: string[] = [];
  if (idade !== null && idade < 18) {
    bloqueios.push(
      `Idade ${idade}: menores de 18 anos exigem acompanhamento com nutricionista ou pediatra.`,
    );
  }
  if (gestante) bloqueios.push("Gestante: encaminhar ao acompanhamento pré-natal especializado.");
  if (amamentando) {
    bloqueios.push("Amamentando: encaminhar ao acompanhamento nutricional especializado.");
  }

  const alergiaLivre = mapearTextoLivre("alergia", cadastro.alergia_outra);
  const intolLivre = mapearTextoLivre("intolerancia", cadastro.intolerancia_outra);
  const alergiasIds = [...new Set([...cadastro.alergias, ...alergiaLivre.mapeados])];
  const intolIds = [...new Set([...cadastro.intolerancias, ...intolLivre.mapeados])];

  const itens: AvaliacaoGuardiao["itens"] = [];
  const restricoesTodas = new Set<string>();
  const avisosSet = new Set<string>();

  const estilo = ESTILOS.find((item) => item.id === cadastro.estilo_alimentar);
  if (estilo) {
    estilo.restricoes.forEach((r) => restricoesTodas.add(r));
    if (estilo.aviso) avisosSet.add(estilo.aviso);
    itens.push({
      grupo: "Estilo",
      label: estilo.label,
      status: "ATENDE",
      motivo: estilo.restricoes.length
        ? "Estilo alimentar vira exclusão por grupo."
        : "Sem exclusão.",
    });
  }

  for (const id of alergiasIds) {
    const regra = ALERGIAS.find((item) => item.id === id);
    if (!regra) continue;
    regra.restricoes.forEach((r) => restricoesTodas.add(r));
    if (regra.aviso) avisosSet.add(regra.aviso);
    itens.push({
      grupo: "Alergia",
      label: regra.label,
      status: "ATENDE",
      motivo: "Exclusão lógica do grupo informado.",
    });
  }
  for (const termo of alergiaLivre.naoMapeados) {
    itens.push({
      grupo: "Alergia",
      label: `"${termo}" (texto livre)`,
      status: "NAO",
      motivo: "Alergia fora da lista fechada: o Guardião não garante a exclusão.",
    });
  }

  for (const id of intolIds) {
    const regra = INTOLERANCIAS.find((item) => item.id === id);
    if (!regra) continue;
    regra.restricoes.forEach((r) => restricoesTodas.add(r));
    if (regra.aviso) avisosSet.add(regra.aviso);
    itens.push({
      grupo: "Intolerância",
      label: regra.label,
      status: "ATENDE",
      motivo: "Exclusão lógica do grupo informado.",
    });
  }
  for (const termo of intolLivre.naoMapeados) {
    avisosSet.add(`Intolerância "${termo}" não verificável automaticamente.`);
    itens.push({
      grupo: "Intolerância",
      label: `"${termo}" (texto livre)`,
      status: "PARCIAL",
      motivo: "Fora da lista fechada: segue apenas com aviso.",
    });
  }

  for (const id of cadastro.condicoes_saude) {
    const cond = CONDICOES.find((item) => item.id === id);
    if (!cond) continue;
    cond.restricoes?.forEach((r) => restricoesTodas.add(r));
    itens.push({
      grupo: "Condição",
      label: cond.label,
      status: cond.status,
      motivo:
        cond.status === "ATENDE"
          ? "Condição compatível com regras gerais, sem validação clínica."
          : cond.status === "PARCIAL"
            ? "Atendimento parcial: orientação geral, sem validação clínica."
            : "Condição não atendida automaticamente: exige acompanhamento especializado.",
    });
  }

  const restricoesSchema = [...restricoesTodas].filter((r) => SCHEMA_RESTRICOES.has(r));
  const restricoesForaSchema = [...restricoesTodas].filter((r) => !SCHEMA_RESTRICOES.has(r));
  for (const r of restricoesForaSchema) {
    avisosSet.add(`Restrição ${r} ainda não é filtrada pelo catálogo do Planejador.`);
  }
  if (itens.some((item) => item.grupo === "Alergia")) {
    avisosSet.add("Contaminação cruzada não verificável: verifique rótulos e preparo.");
  }
  if (itens.some((item) => item.grupo === "Condição")) {
    avisosSet.add(
      "Sem avaliação clínica: este planejamento não substitui orientação de profissional de saúde.",
    );
  }

  let status: AvaliacaoGuardiao["status"] = "ATENDE";
  if (itens.some((item) => item.status === "PARCIAL") || restricoesForaSchema.length > 0) {
    status = "PARCIAL";
  }
  if (
    pendencias.length > 0 ||
    bloqueios.length > 0 ||
    itens.some((item) => item.status === "NAO")
  ) {
    status = "BLOQUEIA";
  }

  const avisos = [...avisosSet];
  const motivos = [
    ...pendencias,
    ...bloqueios,
    ...itens
      .filter((item) => item.status !== "ATENDE" || item.grupo !== "Estilo")
      .map((item) => `${item.grupo}: ${item.label} — ${item.motivo}`),
  ];

  const entrada: EntradaPlanejador | null =
    status === "BLOQUEIA" || idade === null || !refeicoesTraduzidas
      ? null
      : {
          ...(cadastro.nome.trim() ? { nome: cadastro.nome.trim().slice(0, 60) } : {}),
          dados_dri: {
            sexo: cadastro.sexo,
            idade,
            altura_cm: Math.round(cadastro.altura * 1000) / 10,
            peso_kg: cadastro.peso,
            pal: cadastro.pal,
            metodo,
            gestante,
            amamentando,
          },
          regiao: cadastro.regiao,
          restricoes: restricoesSchema,
          nao_misturar: naoMisturar,
          nao_gosta: limparListaLocal(cadastro.nao_gosta),
          avisos,
          refeicoes: refeicoesTraduzidas,
        };

  return {
    status,
    idade: idade ?? 0,
    pal_faixa: faixaPal(cadastro.pal).nome,
    pendencias,
    bloqueios,
    motivos,
    avisos,
    restricoes_fora_schema: restricoesForaSchema,
    itens,
    entrada,
  };
}

function parseIsoUtc(dateIso: string): Date {
  const [year, month, day] = dateIso.split("-").map(Number);
  return new Date(Date.UTC(year!, month! - 1, day!));
}

export function getTodayIso(): string {
  return new Intl.DateTimeFormat("en-CA", { timeZone: "America/Sao_Paulo" }).format(new Date());
}

export function getWeekStartIso(referenceDateIso = getTodayIso()): string {
  const date = parseIsoUtc(referenceDateIso);
  const dayOfWeek = date.getUTCDay();
  const diffToMonday = dayOfWeek === 0 ? -6 : 1 - dayOfWeek;
  return new Date(date.getTime() + diffToMonday * 86_400_000).toISOString().slice(0, 10);
}

export function getWeekDays(startIso: string): string[] {
  const base = parseIsoUtc(startIso).getTime();
  return Array.from({ length: 7 }, (_, index) =>
    new Date(base + index * 86_400_000).toISOString().slice(0, 10),
  );
}

export function shiftWeekIso(startIso: string, deltaWeeks: number): string {
  const base = parseIsoUtc(startIso).getTime();
  return new Date(base + deltaWeeks * 7 * 86_400_000).toISOString().slice(0, 10);
}
