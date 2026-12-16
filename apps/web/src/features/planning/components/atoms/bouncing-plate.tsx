import type { CSSProperties } from "react";

import { cn } from "@/lib/utils";

import "./bouncing-plate.css";

const MAX_FOODS = 6;
const RING_RADIUS_PX = 64;

interface BouncingPlateProps {
  emojis: readonly string[];
  /** Accent of the plate's inner ring (a CSS color, e.g. a token var). */
  tone?: string;
  className?: string;
}

/**
 * A plate in CSS 3D: tilted, slowly turning, with each food standing on it and hopping.
 * The first food sits in the middle; the rest ring around it. Purely decorative.
 */
export function BouncingPlate({ emojis, tone = "var(--primary)", className }: BouncingPlateProps) {
  const foods = emojis.slice(0, MAX_FOODS);
  const ring = foods.length - 1;

  return (
    <div
      className={cn("bouncing-plate", className)}
      style={{ "--tone": tone } as CSSProperties}
      aria-hidden="true"
    >
      <div className="bouncing-plate__tilt">
        <div className="bouncing-plate__floor-shadow" />
        <div className="bouncing-plate__disc" />
        <div className="bouncing-plate__spin">
          {foods.map((emoji, index) => {
            const center = index === 0 && foods.length > 1;
            const angle = center
              ? 0
              : ((index - (foods.length > 1 ? 1 : 0)) * 360) / Math.max(ring, 1);
            const style = {
              "--angle": `${angle}deg`,
              "--radius": `${center || foods.length === 1 ? 0 : RING_RADIUS_PX}px`,
              "--delay": `${index * 0.17}s`,
            } as CSSProperties;
            return (
              <div key={`${emoji}-${index}`} className="bouncing-plate__slot" style={style}>
                <span className="bouncing-plate__shadow" />
                <div className="bouncing-plate__unspin">
                  <div className="bouncing-plate__stand">
                    <span
                      className={cn(
                        "bouncing-plate__food",
                        center && "bouncing-plate__food--center",
                      )}
                    >
                      {emoji}
                    </span>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
