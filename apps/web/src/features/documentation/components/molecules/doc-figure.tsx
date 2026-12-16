import Image from "next/image";

import { cn } from "@/lib/utils";

interface IDocFigureProps {
  src: string;
  alt: string;
  width: number;
  height: number;
  caption?: string;
  narrow?: boolean;
  className?: string;
}

export function DocFigure({
  src,
  alt,
  width,
  height,
  caption,
  narrow,
  className,
}: IDocFigureProps) {
  return (
    <figure className={cn("m-0 space-y-2", narrow && "mx-auto max-w-sm", className)}>
      <a
        href={src}
        target="_blank"
        rel="noreferrer"
        className="block overflow-hidden rounded-xl border bg-white p-3 shadow-[var(--shadow-card)] sm:p-5"
        aria-label={`Abrir imagem em tamanho original: ${alt}`}
      >
        <Image
          src={src}
          alt={alt}
          width={width}
          height={height}
          sizes={narrow ? "384px" : "(min-width: 1280px) 760px, 100vw"}
          unoptimized={src.endsWith(".svg")}
          className="h-auto w-full"
        />
      </a>
      {caption ? (
        <figcaption className="text-muted-foreground text-center text-sm">{caption}</figcaption>
      ) : null}
    </figure>
  );
}
