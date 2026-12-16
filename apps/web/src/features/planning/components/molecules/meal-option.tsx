import { MEAL_LOOKS, MealPlate } from "@/features/planning/components/atoms/meal-plate";
import type { RefeicaoCadastroId } from "@/features/planning/model/catalog";
import { cn } from "@/lib/utils";

interface MealOptionProps {
  meal: RefeicaoCadastroId;
  label: string;
  checked: boolean;
  onToggle: () => void;
  onSpotlight: () => void;
  onSpotlightEnd: () => void;
}

/** A meal of the day: a real checkbox whose visual is the plate, its name and usual hour. */
export function MealOption({
  meal,
  label,
  checked,
  onToggle,
  onSpotlight,
  onSpotlightEnd,
}: MealOptionProps) {
  const inputId = `refeicao-${meal}`;

  return (
    <label
      htmlFor={inputId}
      className="meal-option group flex min-w-0 cursor-pointer flex-col items-center gap-2 rounded-xl px-1 pt-1 pb-2 text-center has-[:disabled]:cursor-not-allowed has-[:disabled]:opacity-60"
      onMouseEnter={onSpotlight}
      onMouseLeave={onSpotlightEnd}
    >
      <input
        id={inputId}
        type="checkbox"
        className="sr-only"
        checked={checked}
        onChange={onToggle}
        onFocus={onSpotlight}
        onBlur={onSpotlightEnd}
      />
      <MealPlate meal={meal} served={checked} />
      <span
        className={cn(
          "text-muted-foreground text-xs leading-tight font-medium text-balance transition-colors duration-[var(--duration-fast)] sm:text-sm",
          checked && "text-foreground font-semibold",
        )}
      >
        {label}
      </span>
      <span className="text-muted-foreground -mt-1 text-[11px] tabular-nums" aria-hidden="true">
        {MEAL_LOOKS[meal].hour}
      </span>
    </label>
  );
}
