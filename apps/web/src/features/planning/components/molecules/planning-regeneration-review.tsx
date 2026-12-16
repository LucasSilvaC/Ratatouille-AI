import { Button } from "@/components/atoms/button";
import { ReviewDialog } from "@/components/molecules/planner-dialog";
import type { HomeCalendarViewModel } from "@/features/planning/view-models/use-home-calendar";

export function PlanningRegenerationReview({ vm }: { vm: HomeCalendarViewModel }) {
  return (
    <ReviewDialog
      open={vm.regenerationReview}
      onOpenChange={(open) => {
        if (!open) vm.cancelRegeneration();
      }}
      title="Preparar planejamento do dia?"
      description={`Data selecionada: ${vm.dayLabel}. As preferências e restrições do perfil serão aplicadas.`}
    >
      <p className="text-sm">
        As opções e escolhas salvas deste dia serão substituídas. Os outros dias serão preservados.
        A sessão ativa corresponderá ao dia preparado.
      </p>
      <div className="mt-6 flex flex-wrap justify-end gap-3">
        <Button variant="outline" onClick={vm.cancelRegeneration}>
          Cancelar
        </Button>
        <Button disabled={vm.busy || !vm.canGenerate} onClick={() => void vm.confirmRegeneration()}>
          Gerar somente este dia
        </Button>
      </div>
    </ReviewDialog>
  );
}
