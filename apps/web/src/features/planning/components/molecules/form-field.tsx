import type { ReactNode } from "react";

import { Label } from "@/components/atoms/label";
import { cn } from "@/lib/utils";

interface FormFieldProps {
  id: string;
  label: string;
  children: ReactNode;
  className?: string;
}

export function FormField({ id, label, children, className }: FormFieldProps) {
  return (
    <div className={cn("min-w-0 space-y-2", className)}>
      <Label htmlFor={id}>{label}</Label>
      {children}
    </div>
  );
}
