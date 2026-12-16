import { ArrowLeft, ArrowRight } from "lucide-react";
import Link from "next/link";

import { docHref } from "@/features/documentation/model/catalog";
import type { IDocSection } from "@/features/documentation/model/documentation.types";
import { cn } from "@/lib/utils";

interface IDocPagerProps {
  previous?: Pick<IDocSection, "slug" | "title">;
  next?: Pick<IDocSection, "slug" | "title">;
  className?: string;
}

const cardClassName =
  "bg-card hover:border-primary flex flex-col gap-1 rounded-xl border p-4 no-underline transition-colors";

export function DocPager({ previous, next, className }: IDocPagerProps) {
  return (
    <nav aria-label="Navegação entre seções" className={cn("grid gap-3 sm:grid-cols-2", className)}>
      {previous ? (
        <Link href={docHref(previous.slug)} className={cardClassName}>
          <span className="text-muted-foreground inline-flex items-center gap-1 text-sm">
            <ArrowLeft className="size-4" aria-hidden="true" /> Anterior
          </span>
          <span className="text-foreground font-semibold">{previous.title}</span>
        </Link>
      ) : (
        <span aria-hidden="true" />
      )}
      {next ? (
        <Link href={docHref(next.slug)} className={cn(cardClassName, "sm:items-end sm:text-right")}>
          <span className="text-muted-foreground inline-flex items-center gap-1 text-sm">
            Próxima <ArrowRight className="size-4" aria-hidden="true" />
          </span>
          <span className="text-foreground font-semibold">{next.title}</span>
        </Link>
      ) : null}
    </nav>
  );
}
