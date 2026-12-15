import { Button } from "@/components/atoms/button";
import type { StatusGuardiao } from "@/features/planning/model/planning.types";
import { cn } from "@/lib/utils";

interface CadastroActionBarProps {
  status: StatusGuardiao;
  reasons: readonly string[];
  busyAction: string | null;
  generationBlocked?: boolean;
  onSaveProfile: () => void;
}

const verdicts: Record<StatusGuardiao, { text: string; dot: string }> = {
  ATENDE: {
    text: "Orientações preliminares: salve para receber a análise do Guardião.",
    dot: "bg-muted-foreground",
  },
  PARCIAL: {
    text: "Orientações preliminares: revise os avisos e salve seu perfil.",
    dot: "bg-warning",
  },
  BLOQUEIA: { text: "Orientações preliminares: revise os campos indicados.", dot: "bg-warning" },
};

/** Sticky footer of the cadastro: keeps the Guardian verdict next to the actions it gates. */
export function CadastroActionBar({
  status,
  reasons,
  busyAction,
  generationBlocked = false,
  onSaveProfile,
}: CadastroActionBarProps) {
  const busy = busyAction !== null;
  const verdict = verdicts[status];

  return (
    <div className="bg-card sticky bottom-4 z-10 space-y-3 rounded-2xl border p-3 shadow-[var(--shadow-panel)] sm:p-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p aria-live="polite" className="flex items-center gap-2.5 text-sm font-medium">
          <span className={cn("size-2.5 shrink-0 rounded-full", verdict.dot)} aria-hidden="true" />
          {verdict.text}
        </p>
        <div className="flex w-full flex-wrap gap-2 sm:w-auto">
          <Button
            type="button"
            variant="outline"
            className="flex-1 sm:flex-none"
            loading={busyAction === "save-profile"}
            disabled={busy}
            onClick={onSaveProfile}
          >
            Salvar perfil
          </Button>
          <Button
            type="submit"
            variant="mouse"
            className="flex-1 sm:flex-none"
            loading={busyAction === "generate-week"}
            loadingLabel="Gerando cardápio da semana…"
            disabled={busy || status === "BLOQUEIA" || generationBlocked}
          >
            Salvar e gerar semana (7 dias)
          </Button>
        </div>
      </div>
      {status !== "ATENDE" && reasons.length > 0 && (
        <ul className="text-muted-foreground max-h-32 list-disc space-y-1 overflow-y-auto border-t pt-3 pl-5 text-sm">
          {reasons.map((reason) => (
            <li key={reason}>{reason}</li>
          ))}
        </ul>
      )}
    </div>
  );
}
