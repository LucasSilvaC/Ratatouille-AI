"use client";

import { FileText, Hash, Search } from "lucide-react";
import Link from "next/link";

import { DocHighlight } from "@/features/documentation/components/molecules/doc-highlight";
import type { IDocSearchEntry } from "@/features/documentation/model/search";
import { useDocSearch } from "@/features/documentation/view-models/use-doc-search";
import { cn } from "@/lib/utils";

interface IDocSearchProps {
  index: readonly IDocSearchEntry[];
  className?: string;
}

const LISTBOX_ID = "doc-search-resultados";

export function DocSearch({ index, className }: IDocSearchProps) {
  const {
    inputRef,
    query,
    terms,
    results,
    activeIndex,
    showPanel,
    changeQuery,
    handleKeyDown,
    openPanel,
    close,
    reset,
    setActiveIndex,
  } = useDocSearch(index);
  const activeId = results[activeIndex] ? `doc-search-${activeIndex}` : undefined;

  return (
    <div
      className={cn("relative", className)}
      onBlur={(event) => {
        if (!event.currentTarget.contains(event.relatedTarget)) close();
      }}
    >
      <label htmlFor="doc-search" className="sr-only">
        Pesquisar na documentação
      </label>
      <Search
        className="text-muted-foreground pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2"
        aria-hidden="true"
      />
      <input
        ref={inputRef}
        id="doc-search"
        type="search"
        role="combobox"
        autoComplete="off"
        aria-expanded={showPanel}
        aria-controls={LISTBOX_ID}
        aria-activedescendant={showPanel ? activeId : undefined}
        placeholder="Pesquisar tópicos, agentes, métricas…"
        value={query}
        onChange={(event) => changeQuery(event.target.value)}
        onFocus={openPanel}
        onKeyDown={handleKeyDown}
        className="bg-card border-input placeholder:text-muted-foreground focus-visible:border-primary h-10 w-full rounded-full border pr-12 pl-9 text-sm outline-none focus-visible:outline-none"
      />
      <kbd className="text-muted-foreground bg-muted pointer-events-none absolute top-1/2 right-3 hidden -translate-y-1/2 rounded px-1.5 py-0.5 font-mono text-[11px] sm:block">
        Ctrl K
      </kbd>
      {showPanel ? (
        <div className="bg-card absolute top-full right-0 left-0 z-30 mt-2 max-h-[70dvh] overflow-y-auto rounded-xl border p-2 shadow-[var(--shadow-panel)] sm:left-auto sm:w-[32rem]">
          {results.length === 0 ? (
            <p className="text-muted-foreground m-0 px-3 py-4 text-sm">
              Nada encontrado para “{query}”.
            </p>
          ) : (
            <ul
              id={LISTBOX_ID}
              role="listbox"
              aria-label="Resultados"
              className="m-0 list-none space-y-1 p-0"
            >
              {results.map((result, resultIndex) => {
                const Icon = result.entry.href.includes("#") ? Hash : FileText;
                return (
                  <li
                    key={result.entry.id}
                    id={`doc-search-${resultIndex}`}
                    role="option"
                    aria-selected={resultIndex === activeIndex}
                    onMouseEnter={() => setActiveIndex(resultIndex)}
                  >
                    <Link
                      href={result.entry.href}
                      onClick={reset}
                      className="in-aria-selected:bg-muted flex gap-3 rounded-lg px-3 py-2.5 no-underline"
                    >
                      <Icon className="text-primary mt-0.5 size-4 shrink-0" aria-hidden="true" />
                      <span className="min-w-0 space-y-0.5">
                        <span className="text-muted-foreground block text-xs">
                          {result.entry.trail}
                        </span>
                        <DocHighlight
                          text={result.entry.title}
                          terms={terms}
                          className="text-foreground block font-semibold"
                        />
                        {result.snippet ? (
                          <DocHighlight
                            text={result.snippet}
                            terms={terms}
                            className="text-muted-foreground line-clamp-2 block text-sm"
                          />
                        ) : null}
                      </span>
                    </Link>
                  </li>
                );
              })}
            </ul>
          )}
        </div>
      ) : null}
    </div>
  );
}
