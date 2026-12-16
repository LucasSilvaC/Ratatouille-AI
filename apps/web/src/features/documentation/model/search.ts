import { categoryTitle, docHref, docSections } from "./catalog";
import type { DocBlock, IDocSection } from "./documentation.types";

export interface IDocSearchEntry {
  id: string;
  href: string;
  /** Título do resultado: nome da seção ou do tópico. */
  title: string;
  /** Caminho exibido abaixo do título, como "Agentes › Guardião". */
  trail: string;
  text: string;
}

export interface IDocSearchResult {
  entry: IDocSearchEntry;
  snippet: string;
}

export interface ITextSegment {
  text: string;
  match: boolean;
}

const SNIPPET_RADIUS = 70;

function plain(text: string): string {
  return text.replace(/[`*]/g, "");
}

function blockText(block: DocBlock): string {
  switch (block.kind) {
    case "heading":
      return "";
    case "paragraph":
    case "callout":
      return [block.kind === "callout" ? block.title : undefined, block.text]
        .filter(Boolean)
        .join(". ");
    case "list":
      return block.items.join(" · ");
    case "table":
      return [...block.rows.map((row) => row.join(": ")), block.caption]
        .filter(Boolean)
        .join(" · ");
    case "image":
      return [block.caption, block.alt].filter(Boolean).join(". ");
    case "code":
      return block.code;
    case "stats":
      return [...block.items.map((item) => `${item.value} ${item.label}`), block.caption]
        .filter(Boolean)
        .join(" · ");
    case "bars":
      return [...block.items.map((item) => `${item.label} ${item.display}`), block.caption]
        .filter(Boolean)
        .join(" · ");
  }
}

function sectionEntries(section: IDocSection): IDocSearchEntry[] {
  const category = categoryTitle(section);
  const href = docHref(section.slug);
  const entries: IDocSearchEntry[] = [
    {
      id: section.slug,
      href,
      title: section.title,
      trail: category,
      text: section.summary,
    },
  ];
  for (const block of section.blocks) {
    if (block.kind === "heading") {
      entries.push({
        id: `${section.slug}#${block.id}`,
        href: `${href}#${block.id}`,
        title: block.text,
        trail: `${category} › ${section.title}`,
        text: "",
      });
      continue;
    }
    const current = entries[entries.length - 1];
    if (current) current.text = [current.text, blockText(block)].filter(Boolean).join(" ");
  }
  return entries.map((entry) => ({ ...entry, text: plain(entry.text) }));
}

/** Índice de busca: uma entrada por seção e por tópico, com o texto que vem até o próximo tópico. */
export function buildDocSearchIndex(): IDocSearchEntry[] {
  return docSections.flatMap(sectionEntries);
}

export function normalizeSearchText(text: string): string {
  return text
    .normalize("NFD")
    .replace(/\p{Diacritic}/gu, "")
    .toLowerCase();
}

export function searchTerms(query: string): string[] {
  return normalizeSearchText(query).split(/\s+/).filter(Boolean);
}

function snippetFor(text: string, terms: readonly string[]): string {
  const normalized = normalizeSearchText(text);
  const positions = terms.map((term) => normalized.indexOf(term)).filter((index) => index >= 0);
  if (positions.length === 0) return text.slice(0, SNIPPET_RADIUS * 2);
  const start = Math.max(0, Math.min(...positions) - SNIPPET_RADIUS);
  const end = Math.min(text.length, start + SNIPPET_RADIUS * 2);
  return `${start > 0 ? "…" : ""}${text.slice(start, end).trim()}${end < text.length ? "…" : ""}`;
}

export function searchDocs(
  index: readonly IDocSearchEntry[],
  query: string,
  limit = 8,
): IDocSearchResult[] {
  const terms = searchTerms(query);
  if (terms.length === 0) return [];
  const phrase = terms.join(" ");

  return index
    .map((entry) => {
      const title = normalizeSearchText(entry.title);
      const trail = normalizeSearchText(entry.trail);
      const text = normalizeSearchText(entry.text);
      if (
        !terms.every((term) => title.includes(term) || trail.includes(term) || text.includes(term))
      ) {
        return undefined;
      }
      const score =
        (title === phrase ? 20 : 0) +
        (title.includes(phrase) ? 10 : 0) +
        terms.reduce(
          (total, term) =>
            total +
            (title.includes(term) ? 4 : 0) +
            (trail.includes(term) ? 1 : 0) +
            (text.includes(term) ? 1 : 0),
          0,
        );
      return { entry, score };
    })
    .filter((item): item is { entry: IDocSearchEntry; score: number } => item !== undefined)
    .sort((left, right) => right.score - left.score)
    .slice(0, limit)
    .map(({ entry }) => ({ entry, snippet: snippetFor(entry.text, terms) }));
}

/** Divide o texto em trechos, marcando os que correspondem aos termos buscados. */
export function highlightSegments(text: string, terms: readonly string[]): ITextSegment[] {
  if (terms.length === 0) return [{ text, match: false }];
  const normalized = normalizeSearchText(text);
  const marks = new Array<boolean>(text.length).fill(false);
  for (const term of terms) {
    let from = normalized.indexOf(term);
    while (from >= 0) {
      marks.fill(true, from, from + term.length);
      from = normalized.indexOf(term, from + term.length);
    }
  }
  const segments: ITextSegment[] = [];
  for (let index = 0; index < text.length; index += 1) {
    const match = marks[index] ?? false;
    const last = segments[segments.length - 1];
    if (last && last.match === match) last.text += text[index];
    else segments.push({ text: text[index] ?? "", match });
  }
  return segments;
}
