import { DocRichText } from "@/features/documentation/components/molecules/doc-rich-text";
import { cn } from "@/lib/utils";

interface IDocTableProps {
  columns: readonly string[];
  rows: readonly (readonly string[])[];
  caption?: string;
  className?: string;
}

export function DocTable({ columns, rows, caption, className }: IDocTableProps) {
  return (
    <div className={cn("bg-card overflow-x-auto rounded-xl border", className)}>
      <table className="w-full border-collapse text-left text-sm">
        {caption ? (
          <caption className="text-muted-foreground caption-bottom border-t px-4 py-3 text-left">
            {caption}
          </caption>
        ) : null}
        <thead className="bg-muted">
          <tr>
            {columns.map((column) => (
              <th key={column} scope="col" className="px-4 py-3 font-semibold whitespace-nowrap">
                {column}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, rowIndex) => (
            <tr key={rowIndex} className="border-t align-top">
              {row.map((cell, cellIndex) => (
                <td key={cellIndex} className="px-4 py-3 leading-relaxed">
                  <DocRichText text={cell} />
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
