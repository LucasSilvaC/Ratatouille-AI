import type { ComponentProps, ReactNode } from "react";

import { Input } from "@/components/atoms/input";
import { Label } from "@/components/atoms/label";
import { cn } from "@/lib/utils";

interface AuthFieldProps extends ComponentProps<typeof Input> {
  id: string;
  label: string;
  error?: string;
  adornment?: ReactNode;
  icon?: ReactNode;
}

export function AuthField({ id, label, error, adornment, icon, ...input }: AuthFieldProps) {
  return (
    <div className="grid gap-1.5">
      <div className="flex items-center justify-between gap-2">
        <Label htmlFor={id}>{label}</Label>
      </div>
      <div className="relative">
        {icon && (
          <span
            aria-hidden="true"
            className="pointer-events-none absolute inset-y-0 left-4 grid place-items-center"
          >
            {icon}
          </span>
        )}
        <Input
          {...input}
          id={id}
          className={cn(icon && "pl-13", adornment && "pr-12")}
          aria-invalid={error ? true : undefined}
          aria-describedby={error ? `${id}-error` : undefined}
        />
        {adornment}
      </div>
      {error && (
        <p id={`${id}-error`} className="text-destructive text-xs">
          {error}
        </p>
      )}
    </div>
  );
}
