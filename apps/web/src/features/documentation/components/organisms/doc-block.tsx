import { Link as LinkIcon } from "lucide-react";

import { DocBarChart } from "@/features/documentation/components/molecules/doc-bar-chart";
import { DocCallout } from "@/features/documentation/components/molecules/doc-callout";
import { DocCode } from "@/features/documentation/components/molecules/doc-code";
import { DocFigure } from "@/features/documentation/components/molecules/doc-figure";
import { DocRichText } from "@/features/documentation/components/molecules/doc-rich-text";
import { DocStatGrid } from "@/features/documentation/components/molecules/doc-stat-grid";
import { DocTable } from "@/features/documentation/components/molecules/doc-table";
import type { DocBlock as DocBlockData } from "@/features/documentation/model/documentation.types";
import { cn } from "@/lib/utils";

interface IDocBlockProps {
  block: DocBlockData;
}

export function DocBlock({ block }: IDocBlockProps) {
  switch (block.kind) {
    case "heading":
      return (
        <h2 id={block.id} className="group mt-12 mb-0 scroll-mt-24 first:mt-0">
          <a href={`#${block.id}`} className="inline-flex items-center gap-2 no-underline">
            {block.text}
            <LinkIcon
              className="text-muted-foreground size-4 opacity-0 transition-opacity group-hover:opacity-100"
              aria-hidden="true"
            />
          </a>
        </h2>
      );
    case "paragraph":
      return (
        <p className="text-muted-foreground m-0 text-[17px] leading-relaxed">
          <DocRichText text={block.text} />
        </p>
      );
    case "list": {
      const ListTag = block.ordered ? "ol" : "ul";
      return (
        <ListTag
          className={cn(
            "text-muted-foreground marker:text-primary m-0 space-y-2 pl-6 leading-relaxed",
            block.ordered ? "list-decimal" : "list-disc",
          )}
        >
          {block.items.map((item) => (
            <li key={item} className="pl-1">
              <DocRichText text={item} />
            </li>
          ))}
        </ListTag>
      );
    }
    case "table":
      return <DocTable columns={block.columns} rows={block.rows} caption={block.caption} />;
    case "callout":
      return <DocCallout tone={block.tone} title={block.title} text={block.text} />;
    case "image":
      return (
        <DocFigure
          src={block.src}
          alt={block.alt}
          width={block.width}
          height={block.height}
          caption={block.caption}
          narrow={block.narrow}
        />
      );
    case "code":
      return <DocCode language={block.language} code={block.code} />;
    case "stats":
      return <DocStatGrid items={block.items} caption={block.caption} />;
    case "bars":
      return <DocBarChart items={block.items} caption={block.caption} />;
  }
}
