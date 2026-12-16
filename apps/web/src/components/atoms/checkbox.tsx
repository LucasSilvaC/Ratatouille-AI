"use client";

import { Check } from "lucide-react";
import { Checkbox as CheckboxPrimitive } from "radix-ui";
import * as React from "react";

import { cn } from "@/lib/utils";

export function Checkbox({
  className,
  ...props
}: React.ComponentProps<typeof CheckboxPrimitive.Root>) {
  return (
    <CheckboxPrimitive.Root
      data-slot="checkbox"
      className={cn(
        "peer bg-card focus-visible:ring-ring disabled:border-disabled disabled:bg-disabled disabled:text-disabled-foreground data-[state=checked]:text-primary-foreground inline-flex size-5 shrink-0 items-center justify-center rounded-md border border-[var(--border-control)] transition-colors outline-none focus-visible:ring-2 focus-visible:ring-offset-2 disabled:cursor-not-allowed aria-invalid:border-[var(--danger)] data-[state=checked]:border-[var(--herb)] data-[state=checked]:bg-[var(--herb)]",
        className,
      )}
      {...props}
    >
      <CheckboxPrimitive.Indicator>
        <Check className="size-4" aria-hidden="true" />
      </CheckboxPrimitive.Indicator>
    </CheckboxPrimitive.Root>
  );
}
