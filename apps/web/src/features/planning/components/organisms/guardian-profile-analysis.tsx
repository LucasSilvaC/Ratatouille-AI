import { Alert } from "@/components/atoms/alert";
import { GuardianAnalysisList } from "@/features/planning/components/molecules/guardian-analysis-list";
import type { SavedGuardianAnalysis } from "@/features/planning/model/guardian-analysis";

export function GuardianProfileAnalysis({
  analysis,
  stale,
}: {
  analysis: SavedGuardianAnalysis;
  stale: boolean;
}) {
  return (
    <section
      aria-labelledby="guardian-profile-analysis"
      className="bg-card space-y-5 rounded-2xl border p-5 break-words sm:p-7"
    >
      <div className="space-y-2" aria-live="polite">
        <h2 id="guardian-profile-analysis" className="text-xl font-bold">
          Análise do seu perfil
        </h2>
        <p className="font-medium">{analysis.statusLabel}</p>
        <p className="text-muted-foreground text-sm">
          Status público do cadastro: {analysis.publicStatus}. Resultado salvo no servidor.
        </p>
        {stale && (
          <Alert>
            A análise salva está desatualizada. Salve novamente para avaliar suas alterações.
          </Alert>
        )}
      </div>
      <GuardianAnalysisList title="Resultado" messages={analysis.reasons} />
      <GuardianAnalysisList title="Avisos" messages={analysis.warnings} />
      <GuardianAnalysisList title="Pendências" messages={analysis.pending} />
      <GuardianAnalysisList title="Bloqueios" messages={analysis.blocks} />
      <GuardianAnalysisList title="Restrições executáveis aplicadas" messages={analysis.rules} />
      <GuardianAnalysisList title="Orientações de segurança" messages={analysis.guidance} />
      <p className="text-muted-foreground text-sm">
        Preferências alimentares expressam suas escolhas. Restrições obrigatórias seguem as regras
        do servidor. Este resultado não substitui acompanhamento profissional.
      </p>
      <details className="rounded-xl border p-4">
        <summary className="focus-visible:ring-ring cursor-pointer font-medium focus-visible:ring-2">
          Fontes e evidências da análise
        </summary>
        <div className="mt-4 space-y-4 text-sm">
          <p className="text-muted-foreground">
            Evidências bibliográficas e sugestões RAG são consultivas: não autorizam regras de saúde
            nem removem pendências.
          </p>
          {analysis.evidence.map((evidence, index) => (
            <div key={`${index}:${evidence.title}`} className="space-y-2">
              <h3 className="font-semibold">{evidence.title}</h3>
              <p>{evidence.text}</p>
              {evidence.suggestion && (
                <p>Sugestão RAG pendente de avaliação: {evidence.suggestion}</p>
              )}
            </div>
          ))}
          {analysis.sources.length ? (
            <ul className="space-y-3">
              {analysis.sources.map((source, index) => (
                <li key={index}>
                  <p className="font-medium">
                    {source.documento}
                    {source.pagina ? ` — página ${source.pagina}` : ""}
                  </p>
                  {source.trecho && (
                    <blockquote className="text-muted-foreground mt-1 border-l-2 pl-3">
                      {source.trecho}
                    </blockquote>
                  )}
                </li>
              ))}
            </ul>
          ) : (
            <p>Nenhuma fonte bibliográfica informada pelo servidor.</p>
          )}
        </div>
      </details>
    </section>
  );
}
