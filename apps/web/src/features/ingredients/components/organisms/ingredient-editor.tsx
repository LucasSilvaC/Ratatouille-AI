import { Button } from "@/components/atoms/button";
import { Input } from "@/components/atoms/input";
import { Label } from "@/components/atoms/label";
import { ReviewDialog } from "@/components/molecules/planner-dialog";
import { ErrorState } from "@/components/molecules/planner-feedback";
import { IngredientClassSelect } from "@/features/ingredients/components/molecules/ingredient-class-select";
import type { IngredientClass } from "@/features/ingredients/model/ingredient.types";
import type { IngredientDialog } from "@/features/ingredients/view-models/use-ingredient-catalog";

interface IngredientEditorProps {
  dialog: IngredientDialog | undefined;
  classes: IngredientClass[];
  saving: boolean;
  error: string;
  onClose: () => void;
  onSubmit: (form: FormData) => void;
}

const dialogCopy = {
  create: { title: "Novo ingrediente", description: "Preencha o código, a descrição e a classe." },
  edit: {
    title: "Editar ingrediente",
    description: "Altere a descrição ou a classe do ingrediente.",
  },
  delete: { title: "Excluir ingrediente?", description: "A exclusão é permanente." },
};

export function IngredientEditor({
  dialog,
  classes,
  saving,
  error,
  onClose,
  onSubmit,
}: IngredientEditorProps) {
  if (!dialog) return null;

  const isDelete = dialog.mode === "delete";
  const ingredient = dialog.mode === "create" ? undefined : dialog.ingredient;
  return (
    <ReviewDialog open onOpenChange={onClose} busy={saving} {...dialogCopy[dialog.mode]}>
      <form
        className="space-y-4"
        onSubmit={(event) => {
          event.preventDefault();
          onSubmit(new FormData(event.currentTarget));
        }}
      >
        {isDelete ? (
          <p className="text-sm wrap-anywhere">
            Você vai excluir <strong>{ingredient?.descricao}</strong>.
          </p>
        ) : (
          <>
            <div className="space-y-2">
              <Label htmlFor="ingredient-editor-code">Código</Label>
              <Input
                id="ingredient-editor-code"
                name="codigo"
                placeholder="Ex.: F/0001"
                required
                defaultValue={ingredient?.codigo}
                readOnly={dialog.mode === "edit" || saving}
                aria-describedby="ingredient-code-help"
              />
              <p id="ingredient-code-help" className="text-muted-foreground text-sm">
                {dialog.mode === "edit"
                  ? "O código identifica o ingrediente e é permanente."
                  : "Use exatamente seis caracteres."}
              </p>
            </div>
            <div className="space-y-2">
              <Label htmlFor="ingredient-editor-description">Descrição</Label>
              <textarea
                id="ingredient-editor-description"
                name="descricao"
                placeholder="Ex.: Maçã verde com casca"
                required
                rows={3}
                className="bg-card focus-visible:ring-ring w-full rounded-xl border border-[var(--border-control)] px-3 py-2 text-base outline-none focus-visible:ring-2 focus-visible:ring-offset-2"
                defaultValue={ingredient?.descricao}
                readOnly={saving}
              />
            </div>
            <IngredientClassSelect
              id="ingredient-editor-class"
              classes={classes}
              defaultValue={ingredient && String(ingredient.classe)}
              disabled={saving}
            />
          </>
        )}
        {error && <ErrorState message={error} />}
        <div className="flex flex-wrap justify-end gap-2">
          <Button variant="outline" disabled={saving} className="cursor-pointer" onClick={onClose}>
            Cancelar
          </Button>
          <Button
            type="submit"
            disabled={saving}
            className={
              isDelete ? "bg-destructive hover:bg-destructive/85 cursor-pointer" : "cursor-pointer"
            }
          >
            {saving ? "Salvando…" : isDelete ? "Excluir ingrediente" : "Salvar ingrediente"}
          </Button>
        </div>
      </form>
    </ReviewDialog>
  );
}
