import { Pencil, Trash2 } from "lucide-react";

import { Button } from "@/components/atoms/button";
import type { Ingredient } from "@/features/ingredients/model/ingredient.types";
import type { IngredientDialog } from "@/features/ingredients/view-models/use-ingredient-catalog";

export function IngredientDetails({
  ingredient,
  classLabel,
  canWrite,
  busy,
  onManage,
}: {
  ingredient: Ingredient;
  classLabel: string;
  canWrite: boolean;
  busy: boolean;
  onManage: (dialog: IngredientDialog) => void;
}) {
  return (
    <div className="space-y-4 p-4 sm:p-5">
      <dl className="space-y-3 text-sm">
        <div>
          <dt className="text-muted-foreground">Descrição completa</dt>
          <dd className="mt-1 font-medium wrap-anywhere whitespace-pre-wrap">
            {ingredient.descricao}
          </dd>
        </div>
        <div className="flex flex-wrap gap-6">
          <div>
            <dt className="text-muted-foreground">Código</dt>
            <dd className="mt-1 font-mono whitespace-pre-wrap">{ingredient.codigo}</dd>
          </div>
          <div>
            <dt className="text-muted-foreground">Classe</dt>
            <dd className="mt-1">{classLabel}</dd>
          </div>
        </div>
      </dl>
      {canWrite && (
        <div className="flex flex-wrap gap-2">
          <Button
            size="sm"
            variant="outline"
            className="cursor-pointer"
            disabled={busy}
            onClick={() => onManage({ mode: "edit", ingredient })}
          >
            <Pencil size={16} aria-hidden="true" />
            Editar
          </Button>
          <Button
            size="sm"
            variant="ghost"
            className="text-destructive cursor-pointer"
            disabled={busy}
            onClick={() => onManage({ mode: "delete", ingredient })}
          >
            <Trash2 size={16} aria-hidden="true" />
            Excluir
          </Button>
        </div>
      )}
    </div>
  );
}
