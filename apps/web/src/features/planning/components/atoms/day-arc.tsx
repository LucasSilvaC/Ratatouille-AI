import { Moon, Sun } from "lucide-react";
import type { CSSProperties } from "react";

import { cn } from "@/lib/utils";

import "./day-arc.css";

const ARC_TOP_PX = 18;
const ARC_HEIGHT_PX = 52;

interface DayArcProps {
  /** Where the sun is across the day, from 0 (dawn) to 1 (night). */
  progress: number;
  night: boolean;
  className?: string;
}

/** Sky arc over the day's meals; the sun travels it and turns into the moon at night. */
export function DayArc({ progress, night, className }: DayArcProps) {
  // The arc is a parabola: highest at noon (0.5), touching the horizon at both ends.
  const height = 4 * progress * (1 - progress);
  const style = {
    "--sun-x": `${progress * 100}%`,
    "--sun-y": `${ARC_TOP_PX + ARC_HEIGHT_PX * (1 - height)}px`,
  } as CSSProperties;

  return (
    <div
      className={cn(
        "day-arc relative h-[88px] overflow-clip [overflow-clip-margin:1.5rem]",
        className,
      )}
      data-night={night}
      style={style}
      aria-hidden="true"
    >
      <span className="day-arc__sky day-arc__sky--day" />
      <span className="day-arc__sky day-arc__sky--night" />
      <svg
        className="text-border absolute inset-x-0 w-full"
        style={{ top: ARC_TOP_PX, height: ARC_HEIGHT_PX }}
        viewBox="0 0 200 100"
        preserveAspectRatio="none"
      >
        <path
          d="M 0 100 Q 100 -100 200 100"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeDasharray="3 7"
          strokeLinecap="round"
          vectorEffect="non-scaling-stroke"
        />
      </svg>
      <span className="day-arc__x">
        <span className="day-arc__y">
          <span className="day-arc__body">
            <Sun className="day-arc__sun" size={22} strokeWidth={2.4} />
            <Moon className="day-arc__moon" size={20} strokeWidth={2.4} />
          </span>
        </span>
      </span>
    </div>
  );
}
