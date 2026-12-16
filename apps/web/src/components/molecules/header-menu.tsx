"use client";

import { Menu, X } from "lucide-react";
import { useId, useRef, useState, type ReactNode } from "react";

import { cn } from "@/lib/utils";

export function HeaderMenu({ children }: { children: ReactNode }) {
  const [open, setOpen] = useState(false);
  const panelId = useId();
  const trigger = useRef<HTMLButtonElement>(null);

  return (
    <>
      <button
        ref={trigger}
        type="button"
        className="hover:bg-muted focus-visible:ring-ring grid size-11 shrink-0 place-items-center rounded-xl focus-visible:ring-2 focus-visible:outline-none lg:hidden"
        aria-label={open ? "Fechar menu" : "Abrir menu"}
        aria-expanded={open}
        aria-controls={panelId}
        onClick={() => setOpen(!open)}
        onKeyDown={(event) => {
          if (event.key === "Escape") setOpen(false);
        }}
      >
        {open ? <X size={24} aria-hidden="true" /> : <Menu size={24} aria-hidden="true" />}
      </button>
      <div
        id={panelId}
        className={cn(
          "w-full flex-wrap items-center justify-between gap-2 border-t pt-3 lg:flex lg:w-auto lg:border-0 lg:pt-0",
          open ? "flex" : "hidden",
        )}
        onClickCapture={(event) => {
          if (event.target instanceof Element && event.target.closest("a")) setOpen(false);
        }}
        onKeyDownCapture={(event) => {
          if (event.key === "Escape") {
            setOpen(false);
            trigger.current?.focus();
          }
        }}
      >
        {children}
      </div>
    </>
  );
}
