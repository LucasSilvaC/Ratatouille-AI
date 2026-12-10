import type { CSSProperties } from "react";

import {
  ACTIVITY_LEVEL_TONES,
  ActivityLevelIcon,
} from "@/features/planning/components/atoms/activity-level-icon";
import type { NivelAtividade } from "@/features/planning/model/catalog";
import { cn } from "@/lib/utils";

interface ActivityLevelStationProps {
  level: NivelAtividade;
  label: string;
  state: "active" | "reached" | "ahead";
  disabled?: boolean;
  onSelect: () => void;
}

/** One stop of the activity scale; stops already passed keep their color. */
export function ActivityLevelStation({
  level,
  label,
  state,
  disabled = false,
  onSelect,
}: ActivityLevelStationProps) {
  const tone = ACTIVITY_LEVEL_TONES[level];
  const style = { "--tone": tone.color, "--tone-ink": tone.ink } as CSSProperties;
  const active = state === "active";

  return (
    <button
      type="button"
      aria-pressed={active}
      disabled={disabled}
      onClick={onSelect}
      style={style}
      className={cn(
        "bg-card hover:bg-muted flex min-h-14 items-center gap-3 rounded-xl border px-3 py-2 text-left text-sm font-medium transition-[background-color,border-color,box-shadow] duration-[var(--duration-medium)] ease-[var(--ease-out)] disabled:cursor-not-allowed disabled:opacity-60",
        active &&
          "border-[var(--tone)] bg-[color-mix(in_oklab,var(--tone)_14%,var(--card))] font-semibold shadow-[var(--shadow-card)] hover:bg-[color-mix(in_oklab,var(--tone)_20%,var(--card))]",
      )}
    >
      <span
        className={cn(
          "bg-muted text-muted-foreground grid size-9 shrink-0 place-items-center rounded-lg transition-[background-color,color] duration-[var(--duration-medium)]",
          state !== "ahead" &&
            "bg-[color-mix(in_oklab,var(--tone)_24%,var(--card))] text-[var(--tone-ink)]",
        )}
      >
        <ActivityLevelIcon level={level} animated={active} size={18} />
      </span>
      {label}
    </button>
  );
}
