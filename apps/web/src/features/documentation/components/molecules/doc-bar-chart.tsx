import type { IDocBar } from "@/features/documentation/model/documentation.types";
import { cn } from "@/lib/utils";

const toneStyles: Record<NonNullable<IDocBar["tone"]>, string> = {
  primary: "bg-primary",
  muted: "bg-muted-foreground/50",
  foreground: "bg-foreground",
};

interface IDocBarChartProps {
  items: readonly IDocBar[];
  caption?: string;
  className?: string;
}

export function DocBarChart({ items, caption, className }: IDocBarChartProps) {
  return (
    <figure className={cn("bg-card m-0 space-y-4 rounded-xl border p-5", className)}>
      <ul className="m-0 list-none space-y-3 p-0">
        {items.map((item) => (
          <li
            key={item.label}
            className="grid items-center gap-x-4 gap-y-1 sm:grid-cols-[minmax(0,14rem)_1fr_4.5rem]"
          >
            <span className="text-sm leading-snug">{item.label}</span>
            <span className="bg-muted h-3 overflow-hidden rounded-full" aria-hidden="true">
              <span
                className={cn("block h-full rounded-full", toneStyles[item.tone ?? "foreground"])}
                style={{ width: `${Math.round(Math.min(Math.max(item.ratio, 0), 1) * 100)}%` }}
              />
            </span>
            <span className="font-heading text-right text-sm font-semibold tabular-nums sm:text-base">
              {item.display}
            </span>
          </li>
        ))}
      </ul>
      {caption ? (
        <figcaption className="text-muted-foreground border-t pt-3 text-sm">{caption}</figcaption>
      ) : null}
    </figure>
  );
}
