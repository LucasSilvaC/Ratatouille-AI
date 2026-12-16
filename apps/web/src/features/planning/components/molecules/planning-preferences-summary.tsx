import type { PlanningPreferencesViewModel } from "@/features/planning/view-models/use-planning-preferences";

export function PlanningPreferencesSummary({ vm }: { vm: PlanningPreferencesViewModel }) {
  if (!vm.snapshot) return null;
  const { preferencias, metas, sessao } = vm.snapshot;
  return (
    <div className="space-y-5 text-sm">
      <section aria-label="Preferências ativas" className="space-y-5">
        <div>
          <h3 className="text-xl">Fora do seu cardápio</h3>
          <p className="text-muted-foreground mt-1">
            Estes alimentos são evitados nas próximas gerações. Toque em um deles para ver o motivo.
          </p>
        </div>
        {vm.vetoTiles.length === 0 ? (
          <p className="bg-muted/50 rounded-xl p-4">
            Nenhum veto alimentar adicional. Os alimentos que você decidir evitar aparecerão aqui.
          </p>
        ) : (
          <ul
            aria-label="Alimentos vetados"
            className="grid grid-cols-2 items-start gap-3 sm:grid-cols-3 lg:grid-cols-4"
          >
            {vm.vetoTiles.map((entry) => (
              <li key={entry.termo}>
                <details className="bg-muted/40 open:bg-card rounded-2xl border p-3">
                  <summary className="focus-visible:ring-ring cursor-pointer rounded-lg text-center outline-none focus-visible:ring-2">
                    <span aria-hidden="true" className="mb-2 block text-4xl">
                      {entry.emoji}
                    </span>
                    <span className="block font-semibold wrap-anywhere">{entry.termo}</span>
                    <span className="text-muted-foreground mt-1 block text-xs">
                      {entry.origem === "guardiao" ? "Restrição obrigatória" : "Sua preferência"}
                    </span>
                  </summary>
                  <div className="text-muted-foreground mt-3 space-y-2 border-t pt-3 text-xs wrap-anywhere">
                    <p>
                      {entry.termo} — {entry.originLabel}
                    </p>
                    <p>{entry.motivo}</p>
                    {entry.fonte && <p>Fonte: {entry.fonte}</p>}
                  </div>
                </details>
              </li>
            ))}
          </ul>
        )}
        {preferencias.criterios_excluidos.length > 0 && (
          <div className="bg-warning-soft rounded-xl p-4">
            <h4 className="font-semibold">Outros cuidados obrigatórios</h4>
            <ul className="mt-2 space-y-2">
              {preferencias.criterios_excluidos.map((entry) => (
                <li key={entry.criterio} className="wrap-anywhere">
                  Restrição obrigatória: {entry.criterio}. {entry.motivo}
                  {entry.fonte && ` Fonte: ${entry.fonte}`}
                </li>
              ))}
            </ul>
          </div>
        )}
        <div className="border-t pt-4">
          <h4 className="font-semibold">Para aparecer menos</h4>
          <p className="text-muted-foreground mt-1">Continuam permitidos, com menor frequência.</p>
          {preferencias.ver_menos.length === 0 ? (
            <p className="mt-2">Nenhuma preferência de frequência.</p>
          ) : (
            <ul className="mt-3 flex flex-wrap gap-2">
              {preferencias.ver_menos.map((entry) => (
                <li
                  key={entry.termo}
                  className="bg-herb-soft text-herb rounded-full px-3 py-2 wrap-anywhere"
                >
                  {entry.termo} — intensidade {entry.nivel} de 3
                </li>
              ))}
            </ul>
          )}
        </div>
      </section>
      <p className="text-muted-foreground text-xs">
        As preferências valem para as próximas gerações. A sessão ativa é de {sessao.data} e pode
        corresponder a outro dia do calendário. Restrições obrigatórias são preservadas.
      </p>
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
