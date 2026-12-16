interface IDocRichTextProps {
  text: string;
  className?: string;
}

const TOKEN = /(`[^`]+`|\*\*[^*]+\*\*|\*[^*]+\*)/g;

/** Renderiza um subconjunto mínimo de Markdown em linha: `código`, **negrito** e *itálico*. */
export function DocRichText({ text, className }: IDocRichTextProps) {
  const parts = text.split(TOKEN).filter(Boolean);
  return (
    <span className={className}>
      {parts.map((part, index) => {
        if (part.startsWith("`")) {
          return (
            <code
              key={index}
              className="bg-muted text-foreground rounded-md px-1.5 py-0.5 font-mono text-[0.85em]"
            >
              {part.slice(1, -1)}
            </code>
          );
        }
        if (part.startsWith("**")) {
          return (
            <strong key={index} className="text-foreground font-semibold">
              {part.slice(2, -2)}
            </strong>
          );
        }
        if (part.startsWith("*")) {
          return <em key={index}>{part.slice(1, -1)}</em>;
        }
        return part;
      })}
    </span>
  );
}
