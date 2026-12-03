"use client";

import { Pause, Play } from "lucide-react";
import { useState, type ReactNode } from "react";

import { Button } from "@/components/atoms/button";
import { FoodBackground, type FoodBackgroundVariant } from "@/components/atoms/food-background";
import { cn } from "@/lib/utils";

const backgrounds: { variant: FoodBackgroundVariant; label: string }[] = [
  { variant: "yakisoba", label: "Yakisoba" },
  { variant: "suco", label: "Suco" },
  { variant: "acai", label: "Açaí" },
  { variant: "feijoada", label: "Feijoada" },
  { variant: "letrinhas", label: "Letrinhas" },
];

interface IFoodBackgroundSwitcherProps {
  children: ReactNode;
  className?: string;
  defaultVariant?: FoodBackgroundVariant;
}

/** Optional controls for previewing all five reusable food backgrounds. */
export function FoodBackgroundSwitcher({
  children,
  className,
  defaultVariant = "yakisoba",
}: IFoodBackgroundSwitcherProps) {
  const [variant, setVariant] = useState(defaultVariant);
  const [animated, setAnimated] = useState(true);

  return (
    <section
      className={cn(
        "bg-anil text-primary-foreground relative isolate overflow-hidden rounded-3xl",
        className,
      )}
    >
      <FoodBackground variant={variant} animated={animated} />
      <div className="px-6 pt-6 sm:px-12 sm:pt-10">
        <div
          role="group"
          aria-label="Fundo de comida"
          className="bg-card text-foreground flex w-fit max-w-full flex-wrap items-center gap-1 rounded-2xl p-1.5"
        >
          {backgrounds.map((background) => (
            <Button
              key={background.variant}
              variant={variant === background.variant ? "default" : "ghost"}
              size="sm"
              aria-pressed={variant === background.variant}
              onClick={() => setVariant(background.variant)}
            >
              {background.label}
            </Button>
          ))}
          <Button
            variant="ghost"
            size="sm"
            aria-label={animated ? "Pausar animação do fundo" : "Animar fundo"}
            aria-pressed={!animated}
            onClick={() => setAnimated(!animated)}
          >
            {animated ? (
              <Pause className="size-4" aria-hidden="true" />
            ) : (
              <Play className="size-4" aria-hidden="true" />
            )}
          </Button>
        </div>
      </div>
      <div className="px-6 py-10 sm:px-12 sm:py-16">{children}</div>
    </section>
  );
}
