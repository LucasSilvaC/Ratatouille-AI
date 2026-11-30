import { Search } from "lucide-react";

import { Button } from "@/components/atoms/button";
import { Card } from "@/components/atoms/card";
import { Input } from "@/components/atoms/input";
import { Label } from "@/components/atoms/label";
import { IngredientClassSelect } from "@/features/ingredients/components/molecules/ingredient-class-select";
import type {
  IngredientClass,
  IngredientFilters as Filters,
} from "@/features/ingredients/model/ingredient.types";

interface IngredientFiltersProps {
  draft: Filters;
  classes: IngredientClass[];
  busy: boolean;
  onChange: (value: Filters) => void;
  onApply: () => void;
  onClear: () => void;
}

export function IngredientFilters({
  draft,
  classes,
  busy,
  onChange,
  onApply,
  onClear,
}: IngredientFiltersProps) {
  return (
    <Card className="p-4 sm:p-5">
      <form
        role="search"
        aria-label="Filtrar ingredientes"
        className="grid items-end gap-3 sm:grid-cols-2 lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)_minmax(0,1fr)_auto]"
        onSubmit={(event) => {
          event.preventDefault();
          onApply();
        }}
      >
        <div className="grid min-w-0 gap-2">
          <Label htmlFor="ingredient-search">Busca</Label>
          <Input
            id="ingredient-search"
            type="search"
            placeholder="Descrição, código ou classe"
            value={draft.search}
            onChange={(event) => onChange({ ...draft, search: event.target.value })}
            disabled={busy}
          />
        </div>
        <div className="grid min-w-0 gap-2">
          <Label htmlFor="ingredient-code-filter">Código exato</Label>
          <Input
            id="ingredient-code-filter"
            placeholder="Ex.: F/0001"
            value={draft.codigo}
            onChange={(event) => onChange({ ...draft, codigo: event.target.value })}
            disabled={busy}
          />
        </div>
        <IngredientClassSelect
          id="ingredient-class-filter"
          classes={classes}
          filterValue={draft.classe}
          onChange={(classe) => onChange({ ...draft, classe })}
          disabled={busy}
        />
        <div className="flex flex-wrap gap-2">
          <Button type="submit" disabled={busy} className="cursor-pointer">
            <Search size={17} aria-hidden="true" />
            Buscar
          </Button>
          <Button variant="ghost" disabled={busy} className="cursor-pointer" onClick={onClear}>
            Limpar
          </Button>
        </div>
      </form>
    </Card>
  );
}
