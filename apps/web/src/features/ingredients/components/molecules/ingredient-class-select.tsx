import { Label } from "@/components/atoms/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/atoms/select";
import type { IngredientClass } from "@/features/ingredients/model/ingredient.types";

interface IngredientClassSelectProps {
  id: string;
  classes: IngredientClass[];
  defaultValue?: string;
  filterValue?: string;
  onChange?: (value: string) => void;
  disabled: boolean;
}

export function IngredientClassSelect({
  id,
  classes,
  defaultValue,
  filterValue,
  onChange,
  disabled,
}: IngredientClassSelectProps) {
  const isFilter = filterValue !== undefined;
  return (
    <div className="grid min-w-0 gap-2">
      <Label htmlFor={id}>Classe</Label>
      <Select
        name="classe"
        value={isFilter ? filterValue || "all" : undefined}
        defaultValue={defaultValue}
        onValueChange={onChange && ((value) => onChange(value === "all" ? "" : value))}
        required={!isFilter}
        disabled={disabled}
      >
        <SelectTrigger id={id} className="hover:border-herb cursor-pointer [&>span]:truncate">
          <SelectValue placeholder="Selecione uma classe" />
        </SelectTrigger>
        <SelectContent>
          {isFilter && (
            <SelectItem value="all" className="cursor-pointer">
              Todas as classes
            </SelectItem>
          )}
          {classes.map(({ id: classId, nome }) => (
            <SelectItem key={classId} value={String(classId)} className="cursor-pointer">
              {nome}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </div>
  );
}
