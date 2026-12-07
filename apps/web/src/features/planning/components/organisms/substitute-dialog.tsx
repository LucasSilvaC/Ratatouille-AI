"use client";

import { Alert } from "@/components/atoms/alert";
import { Button } from "@/components/atoms/button";
import { ReviewDialog } from "@/components/molecules/planner-dialog";
import { ErrorState, LoadingState } from "@/components/molecules/planner-feedback";
import type { SubstituteDialogState } from "@/features/planning/view-models/use-planning-workspace";

interface SubstituteDialogProps {
  state: SubstituteDialogState | null;
  onClose: () => void;
  onConfirmSwap: (codigoNovo: string) => void;
}

export function SubstituteDialog({ state, onClose, onConfirmSwap }: SubstituteDialogProps) {
  return (
    <ReviewDialog
      open={state !== null}
      busy={Boolean(state?.loading)}
      onOpenChange={(open) => {
        if (!open) onClose();
      }}
      title={state ? `Substituir ${state.originalLabel}` : "Substituir alimento"}
      description="Substitutos sugeridos pelo mapa SOM e revalidados pela trava nutricional do agente."
    >
      <div className="space-y-4">
        {state?.loading && <LoadingState message="Consultando substitutos seguros…" />}
        {state?.error && <ErrorState message={state.error} />}
        {state?.resultado && (
          <>
            <p className="text-muted-foreground text-xs">
              Original: <strong>{state.resultado.original.alimento}</strong> (
              {Math.round(state.resultado.original.gramas)} g) · Barrados pela trava:{" "}
              {state.resultado.barrados_pela_trava}
            </p>
            {state.resultado.substitutos.length === 0 ? (
              <Alert>Nenhum substituto aprovado pelas travas nutricionais para este item.</Alert>
            ) : (
              <ul className="max-h-80 space-y-2 overflow-y-auto pr-1">
                {state.resultado.substitutos.map((sub) => (
                  <li
                    key={sub.codigo}
                    className="flex flex-wrap items-center justify-between gap-3 rounded-xl border p-3"
                  >
                    <div className="min-w-0 space-y-0.5">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-semibold">{sub.nome}</span>
                        {sub.comum && (
                          <span className="bg-herb-soft text-herb rounded-full px-2 py-0.5 text-[11px] font-semibold">
                            Comum na refeição
                          </span>
                        )}
                      </div>
                      <p className="text-muted-foreground text-xs tabular-nums">
                        Porção equivalente: {Math.round(sub.gramas)} g · Bem-estar após troca:{" "}
                        {sub.bem_estar_depois.toFixed(2)}
                      </p>
                    </div>
                    <Button
                      type="button"
                      size="sm"
                      disabled={state.loading}
                      onClick={() => onConfirmSwap(sub.codigo)}
                    >
                      Aplicar troca
                    </Button>
                  </li>
                ))}
              </ul>
            )}
          </>
        )}
        <div className="flex justify-end">
          <Button type="button" variant="outline" disabled={state?.loading} onClick={onClose}>
            Fechar
          </Button>
        </div>
      </div>
    </ReviewDialog>
  );
}
