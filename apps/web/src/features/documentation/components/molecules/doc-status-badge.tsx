import type { DocStatus } from "@/features/documentation/model/documentation.types";
import { cn } from "@/lib/utils";

const statusStyles: Record<DocStatus, { label: string; className: string }> = {
  implementado: { label: "Implementado", className: "bg-herb-soft text-herb" },
  opcional: { label: "Opcional", className: "bg-warning-soft text-warning" },
  planejado: { label: "Planejado", className: "bg-muted text-muted-foreground" },
};

interface IDocStatusBadgeProps {
  status: DocStatus;
  compact?: boolean;
  className?: string;
}

export function DocStatusBadge({ status, compact = false, className }: IDocStatusBadgeProps) {
  const style = statusStyles[status];
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full font-semibold whitespace-nowrap",
        compact ? "px-2 py-0.5 text-[11px]" : "px-3 py-1 text-xs",
        style.className,
        className,
      )}
    >
      {style.label}
    </span>
  );
}
