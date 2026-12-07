"use client";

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
}

export function TagGroup({
  title,
  description,
  options,
  selected,
  mode,
  onChange,
  idPrefix,
}: TagGroupProps) {
  function toggle(id: string) {
    if (mode === "single") {
      onChange([id]);
      return;
    }
    onChange(selected.includes(id) ? selected.filter((item) => item !== id) : [...selected, id]);
  }

  return (
    <fieldset className="space-y-3 rounded-2xl border p-4">
      <legend className="px-1 text-base font-semibold">{title}</legend>
      {description && <p className="text-muted-foreground text-sm">{description}</p>}
      <div className="flex flex-wrap gap-2">
        {options.map((option) => {
          const checked = selected.includes(option.id);
          const inputId = `${idPrefix}-${option.id}`;
          return (
            <Label
              key={option.id}
              htmlFor={inputId}
              className={cn(
                "hover:bg-muted flex min-h-10 cursor-pointer items-center gap-2 rounded-full border px-3.5 py-1.5 text-sm transition-colors",
                checked && "border-herb bg-herb-soft text-foreground",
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
    </fieldset>
  );
}
