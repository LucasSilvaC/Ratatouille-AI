import type { IDocStat } from "@/features/documentation/model/documentation.types";
import { cn } from "@/lib/utils";

interface IDocStatGridProps {
  items: readonly IDocStat[];
  caption?: string;
  className?: string;
}

export function DocStatGrid({ items, caption, className }: IDocStatGridProps) {
  return (
    <figure className={cn("m-0 space-y-3", className)}>
      <dl className="m-0 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {items.map((item) => (
          <div
            key={`${item.value}-${item.label}`}
            className="bg-card flex flex-col-reverse gap-1 rounded-xl border p-4 shadow-[var(--shadow-card)]"
          >
            <dt className="text-muted-foreground text-sm leading-snug">{item.label}</dt>
            <dd className="font-heading text-primary m-0 text-3xl font-semibold tracking-tight">
              {item.value}
            </dd>
          </div>
        ))}
      </dl>
      {caption ? (
        <figcaption className="text-muted-foreground text-sm">{caption}</figcaption>
      ) : null}
    </figure>
  );
}
