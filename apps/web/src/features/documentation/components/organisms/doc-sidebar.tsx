import Link from "next/link";

import { DocStatusBadge } from "@/features/documentation/components/molecules/doc-status-badge";
import { docHref } from "@/features/documentation/model/catalog";
import type { IDocNavGroup } from "@/features/documentation/model/documentation.types";
import { cn } from "@/lib/utils";

interface IDocSidebarProps {
  groups: readonly IDocNavGroup[];
  activeSlug: string;
  className?: string;
}

export function DocSidebar({ groups, activeSlug, className }: IDocSidebarProps) {
  return (
    <nav aria-label="Seções da documentação" className={cn("space-y-6", className)}>
      {groups.map((group) => (
        <div key={group.category.id} className="space-y-2">
          <p className="text-muted-foreground m-0 px-3 text-xs font-bold tracking-[0.12em] uppercase">
            {group.category.title}
          </p>
          <ul className="m-0 list-none space-y-0.5 p-0">
            {group.sections.map((section) => {
              const active = section.slug === activeSlug;
              return (
                <li key={section.slug}>
                  <Link
                    href={docHref(section.slug)}
                    aria-current={active ? "page" : undefined}
                    className={cn(
                      "flex items-center justify-between gap-2 rounded-lg px-3 py-2 text-[15px] no-underline transition-colors",
                      "hover:bg-muted text-foreground",
                      "aria-[current=page]:bg-primary-soft aria-[current=page]:text-primary aria-[current=page]:font-semibold",
                    )}
                  >
                    <span>{section.title}</span>
                    {section.status && section.status !== "implementado" ? (
                      <DocStatusBadge status={section.status} compact />
                    ) : null}
                  </Link>
                </li>
              );
            })}
          </ul>
        </div>
      ))}
    </nav>
  );
}
