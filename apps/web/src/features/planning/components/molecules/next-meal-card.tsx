import { ArrowRight, CalendarPlus } from "lucide-react";

import { BouncingPlate } from "@/features/planning/components/atoms/bouncing-plate";
import type { RefeicaoChave } from "@/features/planning/model/planning.types";
import type { HomeCalendarViewModel } from "@/features/planning/view-models/use-home-calendar";
import { cn } from "@/lib/utils";

import "./next-meal-card.css";

type NextMeal = NonNullable<HomeCalendarViewModel["nextMeal"]>;

interface NextMealCardProps {
  meal: NextMeal | null;
  disabled?: boolean;
  onOpen: () => void;
  emptyHref: string;
  emptyLabel: string;
}

const PLATE_TONES: Record<RefeicaoChave, string> = {
  cafe_da_manha: "var(--sunflower)",
  lanche_da_manha: "var(--herb)",
  almoco: "var(--primary)",
  lanche: "var(--herb)",
  lanche_da_tarde: "var(--herb)",
  jantar: "var(--anil)",
};

const cardClass =
  "next-meal-card bg-card/90 text-foreground min-w-0 w-full max-w-sm justify-self-center wrap-anywhere lg:justify-self-end rounded-3xl border border-white/40 p-5 shadow-[var(--shadow-dialog)] backdrop-blur-md";

/** Hero glance at what comes next on the plate, with a way into the meal's details. */
export function NextMealCard({ meal, disabled, onOpen, emptyHref, emptyLabel }: NextMealCardProps) {
  if (!meal) {
    return (
      <div className={cardClass}>
        <p className="text-muted-foreground text-sm font-semibold">Próxima refeição</p>
        <p className="mt-2 text-lg font-semibold">Nada planejado por aqui ainda.</p>
        <a
          href={emptyHref}
          className="text-primary mt-4 inline-flex min-h-11 items-center gap-2 text-sm font-semibold underline-offset-4 hover:underline"
        >
          <CalendarPlus size={17} aria-hidden="true" />
          {emptyLabel}
        </a>
      </div>
    );
  }

  return (
    <section aria-labelledby="next-meal-heading" className={cn(cardClass, "group")}>
      <p className="flex flex-wrap items-center gap-2 text-sm font-semibold">
        {meal.now && <span className="next-meal-card__live" aria-hidden="true" />}
        <span className="text-muted-foreground">Próxima refeição ·</span>
        <span className={cn(meal.now ? "text-primary" : "text-foreground")}>{meal.wait}</span>
      </p>

      {meal.foods.length > 0 && (
        <BouncingPlate
          key={`${meal.dateIso}-${meal.key}`}
          emojis={meal.foods.map((food) => food.emoji)}
          tone={PLATE_TONES[meal.key]}
          className="-mx-2 mt-1"
        />
      )}

      <div className="mt-1 flex items-center gap-3">
        <span
          className={cn("grid size-11 shrink-0 place-items-center rounded-xl text-2xl", meal.tint)}
          aria-hidden="true"
        >
          {meal.emoji}
        </span>
        <div className="min-w-0">
          <h2 id="next-meal-heading" className="text-2xl leading-tight">
            {meal.label}
          </h2>
          <p className="text-muted-foreground text-sm">
            {meal.hour}
            {meal.kcal !== null && ` · ${meal.kcal} kcal`}
          </p>
        </div>
      </div>

      <p className="text-muted-foreground mt-3 line-clamp-2 text-sm font-medium">
        {meal.foods.length > 0 ? meal.shortTitle : meal.title}
      </p>

      <button
        type="button"
        disabled={disabled}
        onClick={onOpen}
        className="bg-primary text-primary-foreground mt-5 inline-flex min-h-11 w-full items-center justify-center gap-2 rounded-xl px-4 text-sm font-semibold transition-colors duration-[var(--duration-fast)] hover:bg-[var(--primary-hover)] disabled:opacity-60"
      >
        Ver no meu prato
        <ArrowRight size={16} aria-hidden="true" />
      </button>
    </section>
  );
}
