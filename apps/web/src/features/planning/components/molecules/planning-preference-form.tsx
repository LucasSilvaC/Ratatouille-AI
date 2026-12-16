import { Button } from "@/components/atoms/button";
import { Input } from "@/components/atoms/input";
import { Label } from "@/components/atoms/label";
import type { PlanningPreferencesViewModel } from "@/features/planning/view-models/use-planning-preferences";

export function PlanningPreferenceForm({ vm }: { vm: PlanningPreferencesViewModel }) {
  const { attachInput } = vm;
  return (
    <form
      className="mt-6 space-y-4 border-t pt-5"
      onSubmit={(event) => {
        event.preventDefault();
        vm.review();
      }}
    >
      <fieldset disabled={vm.busy} className="space-y-3">
        <legend className="mb-3 font-semibold">O que você deseja ajustar?</legend>
        <label className="flex min-h-11 items-center gap-2">
          <input
            type="radio"
            name="preference-kind"
            checked={vm.tool === "evitar_alimento"}
            onChange={() => vm.setTool("evitar_alimento")}
          />
          Evitar um alimento (veto)
        </label>
        <label className="flex min-h-11 items-center gap-2">
          <input
            type="radio"
            name="preference-kind"
            checked={vm.tool === "preferir_menos"}
            onChange={() => vm.setTool("preferir_menos")}
          />
          Ver um alimento com menor frequência
        </label>
        <Label htmlFor="preference-food">Alimento (obrigatório)</Label>
        <Input
          ref={attachInput}
          id="preference-food"
          value={vm.term}
          onChange={(event) => vm.setTerm(event.target.value)}
          minLength={2}
          maxLength={40}
          required
          autoComplete="off"
          placeholder="Ex.: banana"
          aria-describedby="preference-help"
        />
        <p id="preference-help" className="text-muted-foreground text-sm">
          Use o nome do alimento. Ver menos continua permitindo o alimento; evitar impede sua
          inclusão.
        </p>
        <Button type="submit">Revisar alteração</Button>
      </fieldset>
    </form>
  );
}
