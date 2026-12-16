import { ChevronDown, Leaf } from "lucide-react";
import { Fragment } from "react";

import { Card } from "@/components/atoms/card";
import { IngredientDetails } from "@/features/ingredients/components/molecules/ingredient-details";
import type { Ingredient } from "@/features/ingredients/model/ingredient.types";
import type {
  CatalogLayout,
  IngredientDialog,
} from "@/features/ingredients/view-models/use-ingredient-catalog";
import { emojiAlimentoPorNome } from "@/features/planning/model/food-display";

interface IngredientResultsProps {
  items: Ingredient[];
  classNames: ReadonlyMap<number, string>;
  layout: CatalogLayout;
  expanded?: string;
  canWrite: boolean;
  busy: boolean;
  onExpand: (code: string) => void;
  onManage: (dialog: IngredientDialog) => void;
}

export function IngredientResults({
  items,
  classNames,
  layout,
  expanded,
  canWrite,
  busy,
  onExpand,
  onManage,
}: IngredientResultsProps) {
  const classLabelFor = (ingredient: Ingredient) =>
    classNames.get(ingredient.classe) ?? String(ingredient.classe);

  if (layout === "cards") {
    return (
      <ul className="grid items-start gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {items.map((ingredient, index) => {
          const isExpanded = expanded === ingredient.codigo;
          const detailsId = `ingredient-card-details-${index}`;
          return (
            <li key={ingredient.codigo}>
              <Card className="has-[button:hover]:border-herb overflow-hidden transition-colors">
                <button
                  type="button"
                  className="group hover:bg-herb-soft focus-visible:ring-ring grid w-full cursor-pointer grid-cols-[auto_minmax(0,1fr)_auto] items-start gap-3 p-4 text-left transition-colors focus-visible:ring-2 focus-visible:outline-none focus-visible:ring-inset"
                  aria-expanded={isExpanded}
                  aria-controls={detailsId}
                  onClick={() => onExpand(ingredient.codigo)}
                >
                  <Leaf
                    className="bg-herb-soft text-herb size-10 rounded-xl p-2.5"
                    aria-hidden="true"
                  />
                  <span className="min-w-0 space-y-1">
                    <span className="line-clamp-2 min-h-12 font-semibold wrap-anywhere">
                      {ingredient.descricao}
                    </span>
                    <span className="text-muted-foreground block text-sm wrap-anywhere">
                      {classLabelFor(ingredient)}
                    </span>
                  </span>
                  <ChevronDown
                    className="text-herb mt-2 size-4 transition-transform group-aria-expanded:rotate-180"
                    aria-hidden="true"
                  />
                </button>
                <div id={detailsId} className="border-t" hidden={!isExpanded}>
                  {isExpanded && (
                    <IngredientDetails
                      ingredient={ingredient}
                      classLabel={classLabelFor(ingredient)}
                      canWrite={canWrite}
                      busy={busy}
                      onManage={onManage}
                    />
                  )}
                </div>
              </Card>
            </li>
          );
        })}
      </ul>
    );
  }

  return (
    <div className="bg-card overflow-hidden rounded-2xl border">
      <table className="w-full table-fixed text-left text-sm">
        <caption className="sr-only">Catálogo de ingredientes</caption>
        <thead className="bg-muted">
          <tr>
            <th scope="col" className="px-4 py-3 sm:px-5">
              Ingrediente
            </th>
            <th scope="col" className="hidden w-1/4 px-4 py-3 sm:table-cell">
              Classe
            </th>
            <th scope="col" className="w-24 px-3 py-3 sm:w-32 sm:px-4">
              Código
            </th>
          </tr>
        </thead>
        <tbody>
          {items.map((ingredient, index) => {
            const isExpanded = expanded === ingredient.codigo;
            const detailsId = `ingredient-row-details-${index}`;
            const emoji = emojiAlimentoPorNome(ingredient.descricao);
            return (
              <Fragment key={ingredient.codigo}>
                <tr className="hover:bg-herb-soft focus-within:bg-herb-soft relative border-t transition-colors">
                  <th scope="row" className="px-4 py-3 sm:px-5">
                    <button
                      type="button"
                      className="group focus-visible:ring-ring flex min-h-8 w-full cursor-pointer items-center gap-2 rounded text-left font-semibold after:absolute after:inset-0 focus-visible:ring-2 focus-visible:outline-none"
                      aria-expanded={isExpanded}
                      aria-controls={detailsId}
                      onClick={() => onExpand(ingredient.codigo)}
                    >
                      <ChevronDown
                        className="text-herb size-4 shrink-0 transition-transform group-aria-expanded:rotate-180"
                        aria-hidden="true"
                      />
                      {emoji && (
                        <span className="shrink-0 text-xl" aria-hidden="true">
                          {emoji}
                        </span>
                      )}
                      <span className="min-w-0">
                        <span className="line-clamp-2 wrap-anywhere">{ingredient.descricao}</span>
                        <span className="text-muted-foreground block text-xs font-normal wrap-anywhere sm:hidden">
                          {classLabelFor(ingredient)}
                        </span>
                      </span>
                    </button>
                  </th>
                  <td className="text-muted-foreground hidden px-4 py-3 wrap-anywhere sm:table-cell">
                    {classLabelFor(ingredient)}
                  </td>
                  <td className="px-3 py-3 font-mono whitespace-pre-wrap sm:px-4">
                    {ingredient.codigo}
                  </td>
                </tr>
                <tr id={detailsId} hidden={!isExpanded}>
                  <td colSpan={3} className="bg-herb-soft/35 border-t">
                    {isExpanded && (
                      <IngredientDetails
                        ingredient={ingredient}
                        classLabel={classLabelFor(ingredient)}
                        canWrite={canWrite}
                        busy={busy}
                        onManage={onManage}
                      />
                    )}
                  </td>
                </tr>
              </Fragment>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
