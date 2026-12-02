import * as React from "react";

import { cn } from "@/lib/utils";

type IAlertProps = React.HTMLAttributes<HTMLDivElement>;
export function Alert({ className, ...properties }: IAlertProps): React.ReactElement {
  return (
    <div
      className={cn(
        "bg-warning-soft text-warning rounded-xl border border-current/20 p-4 text-sm leading-relaxed",
        className,
      )}
      role="status"
      {...properties}
    />
  );
}
