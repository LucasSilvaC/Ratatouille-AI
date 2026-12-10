import type { LucideIcon } from "lucide-react";
import type { ReactNode } from "react";

import { Card } from "@/components/atoms/card";
import { cn } from "@/lib/utils";

interface FormSectionProps {
  id: string;
  icon: LucideIcon;
  title: string;
  description: string;
  children: ReactNode;
  className?: string;
}

/** One themed group of the cadastro; direct children are separated by hairlines. */
export function FormSection({
  id,
  icon: Icon,
  title,
  description,
  children,
  className,
}: FormSectionProps) {
  const headingId = `${id}-heading`;
  return (
    <Card className={cn("p-5 sm:p-7", className)}>
      <section aria-labelledby={headingId}>
        <header className="flex items-start gap-4">
          <span className="bg-herb-soft text-herb grid size-11 shrink-0 place-items-center rounded-xl">
            <Icon size={20} aria-hidden="true" />
          </span>
          <div className="space-y-1">
            <h2 id={headingId} className="text-xl">
              {title}
            </h2>
            <p className="text-muted-foreground text-sm">{description}</p>
          </div>
        </header>
        <div className="mt-6 divide-y *:py-6 *:first:pt-0 *:last:pb-0">{children}</div>
      </section>
    </Card>
  );
}
