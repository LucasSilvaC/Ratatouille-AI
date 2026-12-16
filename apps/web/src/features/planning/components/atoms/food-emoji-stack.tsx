import { cn } from "@/lib/utils";

interface FoodEmojiStackProps {
  emojis: readonly string[];
  size?: "sm" | "lg";
  max?: number;
  className?: string;
}

const sizes = {
  sm: "size-7 text-sm -ml-2 first:ml-0",
  lg: "size-11 text-2xl -ml-3 first:ml-0",
} as const;

/** Overlapping plates of food emojis; they fan out when the parent `group` is hovered. */
export function FoodEmojiStack({ emojis, size = "sm", max = 4, className }: FoodEmojiStackProps) {
  const shown = emojis.slice(0, max);
  const rest = emojis.length - shown.length;

  return (
    <span className={cn("flex items-center", className)} aria-hidden="true">
      {shown.map((emoji, index) => (
        <span
          key={`${emoji}-${index}`}
          style={{ zIndex: shown.length - index }}
          className={cn(
            "bg-card relative grid shrink-0 place-items-center rounded-full border shadow-[var(--shadow-card)] transition-transform duration-[var(--duration-medium)] ease-[var(--ease-out)] motion-reduce:transition-none",
            index > 0 && "group-hover:translate-x-1 group-focus-visible:translate-x-1",
            index > 1 && "group-hover:translate-x-2 group-focus-visible:translate-x-2",
            index > 2 && "group-hover:translate-x-3 group-focus-visible:translate-x-3",
            sizes[size],
          )}
        >
          {emoji}
        </span>
      ))}
      {rest > 0 && (
        <span
          className={cn(
            "bg-muted text-muted-foreground relative grid shrink-0 place-items-center rounded-full border text-xs font-semibold",
            sizes[size],
          )}
        >
          +{rest}
        </span>
      )}
    </span>
  );
}
