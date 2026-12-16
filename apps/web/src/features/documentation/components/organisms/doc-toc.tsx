import type { IDocHeading } from "@/features/documentation/model/documentation.types";
import { cn } from "@/lib/utils";

interface IDocTocProps {
  headings: readonly IDocHeading[];
  className?: string;
}

export function DocToc({ headings, className }: IDocTocProps) {
  if (headings.length === 0) return null;
  return (
    <nav aria-label="Nesta página" className={cn("space-y-3", className)}>
      <p className="text-muted-foreground m-0 text-xs font-bold tracking-[0.12em] uppercase">
        Nesta página
      </p>
      <ul className="m-0 list-none space-y-1 border-l p-0">
        {headings.map((heading) => (
          <li key={heading.id}>
            <a
              href={`#${heading.id}`}
              className="text-muted-foreground hover:text-primary hover:border-primary -ml-px block border-l-2 border-transparent py-1 pl-3 text-sm leading-snug no-underline"
            >
              {heading.text}
            </a>
          </li>
        ))}
      </ul>
    </nav>
  );
}
