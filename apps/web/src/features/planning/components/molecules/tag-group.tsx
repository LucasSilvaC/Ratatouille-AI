"use client";

import type { ReactNode } from "react";

import { Checkbox } from "@/components/atoms/checkbox";
import { Label } from "@/components/atoms/label";
import { cn } from "@/lib/utils";

export interface TagOption {
  id: string;
  label: string;
  badge?: string;
}

interface TagGroupProps {
  title: string;
  description?: string;
  options: readonly TagOption[];
  selected: readonly string[];
  mode: "single" | "multi";
  onChange: (next: string[]) => void;
  idPrefix: string;
  disabled?: boolean;
  children?: ReactNode;
  className?: string;
}

export function TagGroup({
  title,
  description,
  options,
  selected,
  mode,
  onChange,
  idPrefix,
  disabled = false,
  children,
  className,
}: TagGroupProps) {
  function toggle(id: string) {
    if (mode === "single") {
      onChange([id]);
      return;
    }
    onChange(selected.includes(id) ? selected.filter((item) => item !== id) : [...selected, id]);
  }

  return (
    <fieldset disabled={disabled} className={cn("min-w-0 space-y-3", className)}>
      <legend className="text-base font-semibold">{title}</legend>
      {description && <p className="text-muted-foreground -mt-1 text-sm">{description}</p>}
      <div className="flex flex-wrap gap-2 pt-1">
        {options.map((option) => {
          const checked = selected.includes(option.id);
          const inputId = `${idPrefix}-${option.id}`;
          return (
            <Label
              key={option.id}
              htmlFor={inputId}
              className={cn(
                "hover:bg-muted bg-card has-[:focus-visible]:ring-ring flex min-h-10 cursor-pointer items-center gap-2 rounded-full border px-3.5 py-1.5 text-sm font-medium transition-colors duration-[var(--duration-fast)] has-[:disabled]:cursor-not-allowed has-[:disabled]:opacity-60 has-[:focus-visible]:ring-2",
                checked && "border-herb bg-herb-soft hover:bg-herb-soft text-foreground",
              )}
            >
              {mode === "multi" ? (
                <Checkbox
                  id={inputId}
                  checked={checked}
                  onCheckedChange={() => toggle(option.id)}
                />
              ) : (
                <input
                  id={inputId}
                  type="radio"
                  name={idPrefix}
                  value={option.id}
                  checked={checked}
                  onChange={() => toggle(option.id)}
                  className="accent-herb size-4"
                />
              )}
              <span>{option.label}</span>
              {option.badge && (
                <span className="text-muted-foreground text-[11px] font-normal">
                  ({option.badge})
                </span>
              )}
            </Label>
          );
        })}
      </div>
      {children}
    </fieldset>
  );
}
