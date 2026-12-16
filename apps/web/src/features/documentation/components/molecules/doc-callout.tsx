import { CircleCheck, Info, TriangleAlert } from "lucide-react";

import { DocRichText } from "@/features/documentation/components/molecules/doc-rich-text";
import { cn } from "@/lib/utils";

type DocCalloutTone = "info" | "warning" | "success";

const toneStyles: Record<DocCalloutTone, { icon: typeof Info; className: string }> = {
  info: { icon: Info, className: "border-anil bg-card [&_svg]:text-anil" },
  warning: {
    icon: TriangleAlert,
    className: "border-warning bg-warning-soft [&_svg]:text-warning",
  },
  success: { icon: CircleCheck, className: "border-herb bg-herb-soft [&_svg]:text-herb" },
};

interface IDocCalloutProps {
  tone: DocCalloutTone;
  title?: string;
  text: string;
  className?: string;
}

export function DocCallout({ tone, title, text, className }: IDocCalloutProps) {
  const { icon: Icon, className: toneClassName } = toneStyles[tone];
  return (
    <aside
      className={cn(
        "flex gap-3 rounded-xl border-l-4 p-4 shadow-[var(--shadow-card)]",
        toneClassName,
        className,
      )}
    >
      <Icon className="mt-0.5 size-5 shrink-0" aria-hidden="true" />
      <div className="space-y-1">
        {title ? <p className="text-foreground m-0 font-semibold">{title}</p> : null}
        <p className="text-muted-foreground m-0">
          <DocRichText text={text} />
        </p>
      </div>
    </aside>
  );
}
