"use client";

import { ArrowLeftRight } from "lucide-react";

import { Button } from "@/components/atoms/button";
import type { GrupoAlimento } from "@/features/planning/model/planning.types";

interface MealFoodRowProps {
  food: {
    emoji: string;
    shortName: string;
    fullName: string;
    swapGroup?: GrupoAlimento;
  };
  swapDisabled?: boolean;
  onSwap?: (group: GrupoAlimento, label: string) => void;
}

export function MealFoodRow({ food, swapDisabled, onSwap }: MealFoodRowProps) {
  return (
    <li className="flex items-center gap-3">
      <span
        className="bg-muted grid size-9 shrink-0 place-items-center rounded-full text-lg"
        aria-hidden="true"
      >
        {food.emoji}
      </span>
      <span className="min-w-0 flex-1">
        <span className="block text-sm font-semibold">{food.shortName}</span>
        <span className="text-muted-foreground block truncate text-xs">{food.fullName}</span>
      </span>
      {onSwap && food.swapGroup && (
        <Button
          type="button"
          variant="ghost"
          size="sm"
          className="size-11 shrink-0"
          disabled={swapDisabled}
          aria-label={`Trocar ${food.shortName}`}
          title={`Trocar ${food.shortName}`}
          onClick={() => food.swapGroup && onSwap(food.swapGroup, food.fullName)}
        >
          <ArrowLeftRight size={18} aria-hidden="true" />
        </Button>
      )}
    </li>
  );
}
