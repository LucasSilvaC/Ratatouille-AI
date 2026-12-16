import { highlightSegments } from "@/features/documentation/model/search";

interface IDocHighlightProps {
  text: string;
  terms: readonly string[];
  className?: string;
}

export function DocHighlight({ text, terms, className }: IDocHighlightProps) {
  return (
    <span className={className}>
      {highlightSegments(text, terms).map((segment, index) =>
        segment.match ? (
          <mark key={index} className="bg-primary-soft text-primary rounded-sm px-0.5">
            {segment.text}
          </mark>
        ) : (
          segment.text
        ),
      )}
    </span>
  );
}
