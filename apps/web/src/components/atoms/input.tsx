import * as React from "react";

import { cn } from "@/lib/utils";

export type IInputProps = React.InputHTMLAttributes<HTMLInputElement>;

export function Input({ className, ...properties }: IInputProps): React.ReactElement {
  return (
    <input
      className={cn(
        "bg-card placeholder:text-muted-foreground focus-visible:ring-ring disabled:border-disabled disabled:bg-disabled disabled:text-disabled-foreground flex min-h-12 w-full min-w-0 rounded-xl border border-[var(--border-control)] px-3 py-2 text-base transition-colors duration-[var(--duration-fast)] outline-none focus-visible:ring-2 focus-visible:ring-offset-2 disabled:cursor-not-allowed aria-invalid:border-[var(--danger)] aria-invalid:bg-[var(--danger-soft)] aria-invalid:ring-[var(--danger)]",
        className,
      )}
      {...properties}
    />
  );
}
