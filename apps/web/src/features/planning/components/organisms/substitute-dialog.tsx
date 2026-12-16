"use client";

import { Alert } from "@/components/atoms/alert";
import { Button } from "@/components/atoms/button";
import { ReviewDialog } from "@/components/molecules/planner-dialog";
import { ErrorState, LoadingState } from "@/components/molecules/planner-feedback";
import type { SubstituteDialogState } from "@/features/planning/view-models/use-planning-workspace";
import { useSubstituteDialog } from "@/features/planning/view-models/use-substitute-dialog";

interface SubstituteDialogProps {
  state: SubstituteDialogState | null;
  onClose: () => void;
  onConfirmSwap: (codigoNovo: string) => void;
  onRegenerate?: () => void;
  saving?: boolean;
  exhausted?: boolean;
  cancellableLoading?: boolean;
}

export function SubstituteDialog({
  state,
  onClose,
  onConfirmSwap,
  onRegenerate,
  saving = false,
  exhausted = false,
  cancellableLoading = false,
}: SubstituteDialogProps) {
  const blocked = saving || (Boolean(state?.loading) && !cancellableLoading);
  const vm = useSubstituteDialog(state);
  return (
    <ReviewDialog
      open={state !== null}
      busy={blocked}
      className="max-w-4xl"
      onOpenChange={(open) => {
        if (!open) onClose();
      }}
      title={state ? `Substituir ${state.originalLabel}` : "Substituir alimento"}
      description="Escolha o alimento que combina com sua vontade. A troca só será salva quando você escolher uma opção."
    >
      <div className="space-y-4">
        {state?.loading && <LoadingState message="Consultando substitutos seguros…" />}
        {saving && <LoadingState message="Validando e salvando a troca…" />}
        {state?.error && <ErrorState message={state.error} />}
        {state?.resultado && (
          <>
            <p className="text-muted-foreground flex items-center gap-3 rounded-xl border p-3 text-sm">
              <span
                aria-hidden="true"
                className="bg-muted grid size-12 shrink-0 place-items-center rounded-xl text-3xl"
              >
                {vm.originalEmoji}
              </span>
              <span>
                Atual: <strong>{state.resultado.original.alimento}</strong>
              </span>
            </p>
            {state.resultado.substitutos.length === 0 ? (
              <Alert>
                {exhausted
                  ? "Não há outras alternativas disponíveis nesta busca. Cancele para manter o alimento atual."
                  : "Nenhuma alternativa disponível nesta busca respeita suas restrições alimentares."}
              </Alert>
            ) : (
              <ul className="grid max-h-[55dvh] gap-3 overflow-y-auto pr-1 md:grid-cols-2">
                {vm.options.map((sub) => (
                  <li key={sub.codigo} className="flex flex-col gap-4 rounded-2xl border p-4">
                    <div className="flex min-w-0 items-start gap-3">
                      <span
                        aria-hidden="true"
                        className="bg-muted grid size-14 shrink-0 place-items-center rounded-2xl text-3xl"
                      >
                        {sub.emoji}
                      </span>
                      <div className="min-w-0 space-y-2">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-semibold">{sub.nome}</span>
                          {sub.comum && (
                            <span className="bg-herb-soft text-herb rounded-full px-2 py-0.5 text-[11px] font-semibold">
                              Comum na refeição
                            </span>
                          )}
                        </div>
                        <p className="text-muted-foreground text-xs">{sub.motivo}</p>
                      </div>
                    </div>
                    <Button
                      type="button"
                      size="sm"
                      className="mt-auto w-full"
                      disabled={state.loading || saving}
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
        <div className="flex flex-wrap justify-end gap-2">
          {onRegenerate && (
            <Button
              type="button"
              variant="outline"
              disabled={state?.loading || saving || exhausted}
              onClick={onRegenerate}
            >
              {state?.error ? "Tentar novamente" : "Buscar outras opções"}
            </Button>
          )}
          <Button type="button" variant="outline" disabled={blocked} onClick={onClose}>
            Cancelar
          </Button>
        </div>
      </div>
    </ReviewDialog>
  );
}
