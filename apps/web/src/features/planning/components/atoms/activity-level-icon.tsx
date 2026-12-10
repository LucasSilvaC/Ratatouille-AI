import { BicepsFlexed, Bike, Footprints, Sofa, type LucideIcon } from "lucide-react";

import type { NivelAtividade } from "@/features/planning/model/catalog";
import { cn } from "@/lib/utils";

import "./activity-level-icon.css";

/** Color ramp of the activity scale: calm anil to energetic terracotta. `ink` passes text contrast. */
export const ACTIVITY_LEVEL_TONES: Record<
  NivelAtividade,
  { Icon: LucideIcon; color: string; ink: string }
> = {
  inativo: { Icon: Sofa, color: "var(--anil)", ink: "var(--anil)" },
  pouco_ativo: { Icon: Footprints, color: "var(--herb)", ink: "var(--herb)" },
  ativo: { Icon: Bike, color: "var(--sunflower)", ink: "var(--warning)" },
  muito_ativo: { Icon: BicepsFlexed, color: "var(--primary)", ink: "var(--primary)" },
};

interface ActivityLevelIconProps {
  level: NivelAtividade;
  animated?: boolean;
  size?: number;
  className?: string;
}

/** Icon of an activity level; when `animated`, it acts the level out (dozing, walking, pedaling, flexing). */
export function ActivityLevelIcon({
  level,
  animated = false,
  size = 20,
  className,
}: ActivityLevelIconProps) {
  const { Icon } = ACTIVITY_LEVEL_TONES[level];

  return (
    <span
      className={cn("activity-icon", className)}
      data-level={level}
      data-animated={animated}
      aria-hidden="true"
    >
      {level === "muito_ativo" && <span className="activity-icon__pulse" />}
      <Icon className="activity-icon__glyph" size={size} strokeWidth={2.2} />
      {level === "inativo" && (
        <>
          <span className="activity-icon__z">z</span>
          <span className="activity-icon__z activity-icon__z--late">z</span>
        </>
      )}
    </span>
  );
}
