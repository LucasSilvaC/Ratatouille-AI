import { cva, type VariantProps } from "class-variance-authority";
import * as React from "react";

import { MouseLoader } from "@/components/atoms/mouse-loader";
import { cn } from "@/lib/utils";

const buttonVariants = cva(
  "inline-flex shrink-0 items-center justify-center gap-2 rounded-xl text-sm font-semibold border border-transparent transition-[background-color,border-color,color,transform] duration-[var(--duration-fast)] motion-reduce:transition-none active:translate-y-px disabled:translate-y-0 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:pointer-events-none disabled:border-disabled disabled:bg-disabled disabled:text-disabled-foreground",
  {
    variants: {
      variant: {
        default:
          "bg-primary text-primary-foreground hover:bg-[var(--primary-hover)] active:bg-[var(--primary-pressed)]",
        mouse:
          "bg-primary text-primary-foreground hover:bg-[var(--primary-hover)] active:bg-[var(--primary-pressed)]",
        outline: "border border-[var(--border-control)] bg-card text-foreground hover:bg-muted",
        ghost: "text-foreground hover:bg-muted",
      },
      size: {
        default: "min-h-12 px-5 py-3",
        sm: "min-h-11 px-3 py-2",
        lg: "min-h-14 px-6 py-4 text-base",
      },
    },
    defaultVariants: { variant: "default", size: "default" },
  },
);

export interface IButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>, VariantProps<typeof buttonVariants> {
  loading?: boolean;
  loadingLabel?: string;
}

export function Button({
  className,
  size,
  variant,
  type = "button",
  loading = false,
  loadingLabel,
  disabled,
  children,
  ...properties
}: IButtonProps): React.ReactElement {
  return (
    <button
      type={type}
      className={cn(buttonVariants({ size, variant }), className)}
      {...properties}
      disabled={disabled || loading}
      aria-busy={loading || properties["aria-busy"]}
    >
      {loading && <MouseLoader compact className="mouse-loader--button" />}
      {loading ? (loadingLabel ?? children) : children}
    </button>
  );
}
