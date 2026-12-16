import type { PlanningPreferencesViewModel } from "@/features/planning/view-models/use-planning-preferences";

export function PlanningPreferencesSummary({ vm }: { vm: PlanningPreferencesViewModel }) {
  if (!vm.snapshot) return null;
  const { preferencias, metas, sessao } = vm.snapshot;
  return (
    <div className="space-y-5 text-sm">
      <p className="text-muted-foreground">
        Sessão ativa de {sessao.data}. Ela pode corresponder a outro dia do calendário. As
        preferências serão salvas no perfil para as próximas gerações.
      </p>
      <section aria-label="Preferências ativas" className="space-y-2">
        <h3 className="text-lg">Preferências ativas</h3>
        <p className="font-semibold">Evitar (veto)</p>
        {preferencias.evitar.length === 0 && <p>Nenhum veto alimentar adicional.</p>}
        <ul className="space-y-2">
          {preferencias.evitar.map((entry) => (
            <li key={entry.termo} className="wrap-anywhere">
              {entry.termo} —{" "}
              {entry.origem === "guardiao"
                ? "Restrição obrigatória do Guardião"
                : "Preferência pessoal: veto"}
              . {entry.motivo}
              {entry.fonte && ` Fonte: ${entry.fonte}`}
            </li>
          ))}
        </ul>
        <p className="font-semibold">Ver menos (flexível)</p>
        {preferencias.ver_menos.length === 0 && <p>Nenhuma preferência de frequência.</p>}
        <ul>
          {preferencias.ver_menos.map((entry) => (
            <li key={entry.termo} className="wrap-anywhere">
              {entry.termo} — intensidade {entry.nivel} de 3
            </li>
          ))}
        </ul>
        <ul>
          {preferencias.criterios_excluidos.map((entry) => (
            <li key={entry.criterio} className="wrap-anywhere">
              Restrição obrigatória: {entry.criterio}. {entry.motivo}
              {entry.fonte && ` Fonte: ${entry.fonte}`}
            </li>
          ))}
        </ul>
      </section>
      <details className="rounded-xl border p-4">
        <summary className="cursor-pointer font-semibold">
          Consultar metas e faixas nutricionais
        </summary>
        <p className="text-muted-foreground mt-3">
          Origem: {metas.origem === "guardiao" ? "políticas do Guardião" : "padrão do Planejador"}.
          As faixas são somente para consulta.
        </p>
        <dl className="mt-3 space-y-3">
          {vm.macroRows.map((macro) => (
            <div key={macro.label}>
              <dt className="font-semibold">{macro.label}</dt>
              <dd>
                Meta: {macro.target}. Faixa: {macro.range}.
              </dd>
            </div>
          ))}
        </dl>
        {metas.fichas.map((source, index) => (
          <p key={index} className="mt-3 wrap-anywhere">
            {source.motivo} {source.fonte}{" "}
            {source.revisado_por && `Revisado por: ${source.revisado_por}`}
          </p>
        ))}
      </details>
    </div>
  );
}
