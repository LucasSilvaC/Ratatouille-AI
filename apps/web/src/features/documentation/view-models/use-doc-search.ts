"use client";

import { useRouter } from "next/navigation";
import { type KeyboardEvent, useEffect, useMemo, useRef, useState } from "react";

import {
  type IDocSearchEntry,
  type IDocSearchResult,
  searchDocs,
  searchTerms,
} from "@/features/documentation/model/search";

export function useDocSearch(index: readonly IDocSearchEntry[]) {
  const router = useRouter();
  const inputRef = useRef<HTMLInputElement>(null);
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(false);
  const [activeIndex, setActiveIndex] = useState(0);

  const results = useMemo(() => searchDocs(index, query), [index, query]);
  const terms = useMemo(() => searchTerms(query), [query]);
  const hasQuery = terms.length > 0;

  useEffect(() => {
    function focusSearch(event: globalThis.KeyboardEvent) {
      const target = event.target as HTMLElement | null;
      const typing = target?.closest("input, textarea, [contenteditable='true']");
      const shortcut = (event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k";
      if (shortcut || (event.key === "/" && !typing)) {
        event.preventDefault();
        inputRef.current?.focus();
        setOpen(true);
      }
    }
    window.addEventListener("keydown", focusSearch);
    return () => window.removeEventListener("keydown", focusSearch);
  }, []);

  function close() {
    setOpen(false);
    setActiveIndex(0);
  }

  function reset() {
    close();
    setQuery("");
    inputRef.current?.blur();
  }

  function go(result: IDocSearchResult) {
    reset();
    router.push(result.entry.href);
  }

  function changeQuery(value: string) {
    setQuery(value);
    setActiveIndex(0);
    setOpen(true);
  }

  function handleKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === "Escape") {
      close();
      inputRef.current?.blur();
      return;
    }
    if (results.length === 0) return;
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      const step = event.key === "ArrowDown" ? 1 : -1;
      setActiveIndex((current) => (current + step + results.length) % results.length);
    } else if (event.key === "Enter") {
      event.preventDefault();
      const selected = results[activeIndex];
      if (selected) go(selected);
    }
  }

  return {
    inputRef,
    query,
    terms,
    results,
    activeIndex,
    showPanel: open && hasQuery,
    changeQuery,
    handleKeyDown,
    openPanel: () => setOpen(true),
    close,
    reset,
    setActiveIndex,
  };
}
