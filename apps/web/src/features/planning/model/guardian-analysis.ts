import type { AvaliacaoGuardiao, EntradaPlanejador, ReferenciaFonte } from "./planning.types";

const statusLabels = {
  PERMITIDO: "PERMITIDO — Planejamento permitido",
  COM_CUIDADOS: "COM_CUIDADOS — Planejamento com cuidados",
  PENDENTE: "PENDENTE — Aguardando análise de segurança",
  NAO_PERMITIDO: "NAO_PERMITIDO — Planejamento não permitido",
};

export function prepareGuardianAnalysis(
  assessment: AvaliacaoGuardiao,
  entry: EntradaPlanejador | null,
) {
  const guardian = assessment.guardiao;
  const status = assessment.status_guardiao ?? guardian?.status_atendimento;
  const sources: ReferenciaFonte[] = [
    ...(guardian?.justificativa.fontes ?? []),
    ...(guardian?.regras_operacionais.flatMap((rule) => rule.fontes) ?? []),
    ...(guardian?.alertas.flatMap((alert) => alert.fontes) ?? []),
    ...(guardian?.orientacoes_seguranca.flatMap((guidance) => guidance.fontes) ?? []),
    ...(guardian?.respostas_nutripedia.flatMap((response) => [
      ...response.fontes,
      ...(response.sugestao_politica?.fontes ?? []),
      ...(response.sugestao_politica?.regras_sugeridas.flatMap((rule) => rule.fontes) ?? []),
    ]) ?? []),
  ];
  const rules = [
    ...(guardian?.restricoes.map(
      (restriction) => `${restriction.identificador} — ${restriction.proveniencia.referencia}`,
    ) ??
      entry?.restricoes ??
      []),
    ...(guardian?.regras_operacionais.map(
      (rule) => `${rule.declaracao}: ${rule.restricoes_planejador.join(", ")}`,
    ) ?? []),
    ...(entry?.ingredientes_excluidos?.map(
      (excluded) =>
        `Excluir ingrediente: ${excluded.identificador}${excluded.proveniencia ? ` — ${excluded.proveniencia.referencia}` : ""}`,
    ) ?? []),
    ...(entry?.criterios_excluidos?.map((criterion) => `Excluir critério: ${criterion.criterio}`) ??
      []),
    ...(entry?.faixas_macro?.map(
      (range) =>
        `Faixas obrigatórias: ${range.carboidrato_pct ? `carboidratos ${range.carboidrato_pct.join(" a ")}%` : ""}${range.gordura_pct ? `; gorduras ${range.gordura_pct.join(" a ")}%` : ""}. Proveniência: ${range.revisado_por}${range.fonte ? ` — ${range.fonte}` : ""}`,
    ) ?? []),
  ];

  return {
    statusLabel: status
      ? statusLabels[status]
      : "Estado canônico não informado nesta análise salva.",
    publicStatus: assessment.status,
    reasons: assessment.motivos ?? [],
    warnings: assessment.avisos ?? [],
    pending: assessment.pendencias ?? [],
    blocks: assessment.bloqueios ?? [],
    rules: [...new Set(rules)],
    guidance: guardian?.orientacoes_seguranca.map((orientation) => orientation.texto) ?? [],
    evidence:
      guardian?.respostas_nutripedia.map((response) => ({
        title: `${response.categoria}: ${response.declaracao}`,
        text: response.texto,
        suggestion: response.sugestao_politica?.justificativa ?? null,
      })) ?? [],
    sources: [...new Map(sources.map((source) => [JSON.stringify(source), source])).values()],
  };
}

export type SavedGuardianAnalysis = ReturnType<typeof prepareGuardianAnalysis>;
