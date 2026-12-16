import { Menu } from "lucide-react";
import type { ReactNode } from "react";

import { DocHeader } from "@/features/documentation/components/organisms/doc-header";
import { DocSidebar } from "@/features/documentation/components/organisms/doc-sidebar";
import { DocToc } from "@/features/documentation/components/organisms/doc-toc";
import type { IDocHeading, IDocNavGroup } from "@/features/documentation/model/documentation.types";
import type { IDocSearchEntry } from "@/features/documentation/model/search";

interface IDocShellProps {
  navigation: readonly IDocNavGroup[];
  headings: readonly IDocHeading[];
  searchIndex: readonly IDocSearchEntry[];
  activeSlug: string;
  children: ReactNode;
}

export function DocShell({
  navigation,
  headings,
  searchIndex,
  activeSlug,
  children,
}: IDocShellProps) {
  return (
    <div className="min-h-dvh">
      <DocHeader searchIndex={searchIndex} />
      <div className="mx-auto grid max-w-[1440px] gap-8 px-4 md:px-8 lg:grid-cols-[16rem_minmax(0,1fr)] xl:grid-cols-[16rem_minmax(0,1fr)_14rem]">
        <aside className="lg:sticky lg:top-[65px] lg:h-[calc(100dvh-65px)] lg:overflow-y-auto lg:py-8">
          <details className="group bg-card mt-4 rounded-xl border lg:hidden">
            <summary className="flex cursor-pointer list-none items-center gap-2 px-4 py-3 font-semibold">
              <Menu className="size-5" aria-hidden="true" />
              Navegar pela documentação
            </summary>
            <DocSidebar groups={navigation} activeSlug={activeSlug} className="border-t p-3" />
          </details>
          <DocSidebar groups={navigation} activeSlug={activeSlug} className="hidden lg:block" />
        </aside>
        <main id="conteudo" className="min-w-0 py-8 lg:py-10">
          {children}
        </main>
        <aside className="hidden xl:sticky xl:top-[65px] xl:block xl:h-[calc(100dvh-65px)] xl:overflow-y-auto xl:py-10">
          <DocToc headings={headings} />
        </aside>
      </div>
    </div>
  );
}
