import { cn } from "@/lib/utils";

interface IDocCodeProps {
  language: string;
  code: string;
  className?: string;
}

export function DocCode({ language, code, className }: IDocCodeProps) {
  return (
    <figure className={cn("bg-anil-deep m-0 overflow-hidden rounded-xl", className)}>
      <figcaption className="text-anil-foreground border-b border-white/10 px-4 py-2 font-mono text-xs tracking-wide uppercase">
        {language}
      </figcaption>
      <pre className="m-0 overflow-x-auto p-4 text-[13px] leading-relaxed text-white">
        <code>{code}</code>
      </pre>
    </figure>
  );
}
