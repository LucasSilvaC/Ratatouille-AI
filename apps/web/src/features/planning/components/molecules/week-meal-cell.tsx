import { CheckCircle2 } from "lucide-react";

import { FoodEmojiStack } from "@/features/planning/components/atoms/food-emoji-stack";
import type { HomeCalendarViewModel } from "@/features/planning/view-models/use-home-calendar";
import { cn } from "@/lib/utils";

type WeekMeal = HomeCalendarViewModel["columns"][number]["meals"][number];

interface WeekMealCellProps {
  item: WeekMeal;
  dayLabel: string;
  focused: boolean;
  disabled: boolean;
  onOpen: () => void;
}

/** One meal of one day in the week grid: emojis first, short names, energy. */
export function WeekMealCell({ item, dayLabel, focused, disabled, onOpen }: WeekMealCellProps) {
  const planned = item.foods.length > 0;

  return (
    <button
      type="button"
      disabled={disabled}
      onClick={onOpen}
      aria-label={`${item.label}, ${dayLabel}: ${item.title}. Abrir detalhes`}
      className={cn(
        "group hover:ring-primary flex w-full flex-col gap-2 rounded-xl p-3 text-left transition-[box-shadow,transform] duration-[var(--duration-fast)] hover:-translate-y-0.5 hover:ring-1 disabled:opacity-50 motion-reduce:transition-none motion-reduce:hover:translate-y-0",
        focused ? "min-h-40" : "min-h-32",
        item.meal ? item.tint : "bg-background text-muted-foreground",
      )}
    >
      {planned ? (
        <>
          <FoodEmojiStack
            emojis={item.foods.map((food) => food.emoji)}
            size={focused ? "lg" : "sm"}
          />
          <span
            className={cn(
              "text-xs leading-snug font-semibold",
              focused ? "line-clamp-4 text-sm" : "line-clamp-2",
            )}
          >
            {item.shortTitle}
          </span>
          <span className="text-muted-foreground mt-auto flex items-center justify-between gap-1 text-xs tabular-nums">
            {item.kcal} kcal
            {item.chosen && <CheckCircle2 className="text-herb size-3.5" aria-hidden="true" />}
          </span>
        </>
      ) : (
        <span className="text-xs leading-snug font-medium">
          {item.meal ? item.title : "Sem planejamento"}
        </span>
      )}
    </button>
  );
}
