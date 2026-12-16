import type { CalendarMealSlot } from "@/features/planning/model/home-calendar";
import type { RefeicaoChave } from "@/features/planning/model/planning.types";

interface MealFilterChipsProps {
  meals: readonly CalendarMealSlot[];
  value: RefeicaoChave | "todas";
  onChange: (next: RefeicaoChave | "todas") => void;
}

const chipClass =
  "aria-pressed:bg-primary aria-pressed:text-primary-foreground aria-pressed:border-primary hover:bg-muted bg-card inline-flex min-h-10 items-center gap-2 rounded-full border px-3.5 text-sm font-medium transition-colors duration-[var(--duration-fast)]";

/** Shows the whole week or a single meal across the week. */
export function MealFilterChips({ meals, value, onChange }: MealFilterChipsProps) {
  return (
    <div role="group" aria-label="Ver refeições" className="flex flex-wrap gap-2">
      <button
        type="button"
        aria-pressed={value === "todas"}
        onClick={() => onChange("todas")}
        className={chipClass}
      >
        Todas
      </button>
      {meals.map((meal) => (
        <button
          key={meal.key}
          type="button"
          aria-pressed={value === meal.key}
          onClick={() => onChange(meal.key)}
          className={chipClass}
        >
          <span aria-hidden="true">{meal.emoji}</span>
          {meal.label}
        </button>
      ))}
    </div>
  );
}
