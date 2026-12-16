import { Apple, Coffee, Cookie, CookingPot, Soup, type LucideIcon } from "lucide-react";
import type { CSSProperties } from "react";

import type { RefeicaoCadastroId } from "@/features/planning/model/catalog";
import { cn } from "@/lib/utils";

import "./meal-plate.css";

/** Look of each meal along the day: icon, tone, usual hour, and whether it is served hot. */
export const MEAL_LOOKS: Record<
  RefeicaoCadastroId,
  { Icon: LucideIcon; tone: string; ink: string; hour: string; hot: boolean }
> = {
  cafe: { Icon: Coffee, tone: "var(--sunflower)", ink: "var(--warning)", hour: "7h", hot: true },
  lanche_manha: { Icon: Apple, tone: "var(--herb)", ink: "var(--herb)", hour: "10h", hot: false },
  almoco: { Icon: Soup, tone: "var(--primary)", ink: "var(--primary)", hour: "12h", hot: true },
  lanche_tarde: { Icon: Cookie, tone: "var(--herb)", ink: "var(--herb)", hour: "16h", hot: false },
  jantar: { Icon: CookingPot, tone: "var(--anil)", ink: "var(--anil)", hour: "20h", hot: true },
};

interface MealPlateProps {
  meal: RefeicaoCadastroId;
  served: boolean;
  className?: string;
}

/** A plate seen from above that turns over in 3D and gets served when the meal is chosen. */
export function MealPlate({ meal, served, className }: MealPlateProps) {
  const look = MEAL_LOOKS[meal];
  const style = { "--tone": look.tone, "--tone-ink": look.ink } as CSSProperties;

  return (
    <span
      className={cn("meal-plate", className)}
      data-served={served}
      data-hot={look.hot}
      style={style}
      aria-hidden="true"
    >
      <span className="meal-plate__shadow" />
      <span className="meal-plate__body">
        <span className="meal-plate__face meal-plate__face--empty">
          <look.Icon size={20} strokeWidth={1.8} />
        </span>
        <span className="meal-plate__face meal-plate__face--served">
          <span className="meal-plate__steam" />
          <span className="meal-plate__steam meal-plate__steam--late" />
          <look.Icon className="meal-plate__food" size={24} strokeWidth={2.2} />
        </span>
      </span>
    </span>
  );
}
