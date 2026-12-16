import Image from "next/image";
import Link from "next/link";

import { DocSearch } from "@/features/documentation/components/organisms/doc-search";
import { DOCS_BASE_PATH } from "@/features/documentation/model/catalog";
import type { IDocSearchEntry } from "@/features/documentation/model/search";

interface IDocHeaderProps {
  searchIndex: readonly IDocSearchEntry[];
}

export function DocHeader({ searchIndex }: IDocHeaderProps) {
  return (
    <header className="bg-background/95 sticky top-0 z-20 border-b backdrop-blur">
      <div className="mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-4 px-4 py-3 sm:flex-nowrap md:px-8">
        <Link
          href={DOCS_BASE_PATH}
          className="font-heading flex shrink-0 items-center gap-2 text-xl font-semibold tracking-tight no-underline"
          aria-label="Documentação do RatatouilleAI, início"
        >
          <Image src="/brand/ratatouille-ai.svg" alt="" width={36} height={36} className="size-9" />
          <span className="hidden sm:inline">
            Ratatouille<span className="text-primary">AI</span>
          </span>
          <span className="bg-muted text-muted-foreground ml-1 hidden rounded-full px-2.5 py-0.5 font-sans text-xs font-semibold tracking-normal md:inline">
            Documentação
          </span>
        </Link>
        <DocSearch index={searchIndex} className="order-last w-full sm:order-none sm:max-w-md" />
        <Link
          href="/documentacao/app"
          className="bg-primary text-primary-foreground shrink-0 rounded-full px-4 py-2 text-sm font-semibold"
        >
          Ir para o app
        </Link>
      </div>
    </header>
  );
}
