export type DocStatus = "implementado" | "opcional" | "planejado";

export type DocCategoryId =
  "visao-geral" | "telas" | "agentes" | "inteligencia" | "plataforma" | "qualidade";

export interface IDocStat {
  value: string;
  label: string;
}

export interface IDocBar {
  label: string;
  /** Valor de 0 a 1 em relação ao máximo do gráfico. */
  ratio: number;
  display: string;
  tone?: "primary" | "muted" | "foreground";
}

export type DocBlock =
  | { kind: "heading"; id: string; text: string }
  | { kind: "paragraph"; text: string }
  | { kind: "list"; items: readonly string[]; ordered?: boolean }
  | {
      kind: "table";
      columns: readonly string[];
      rows: readonly (readonly string[])[];
      caption?: string;
    }
  | { kind: "callout"; tone: "info" | "warning" | "success"; title?: string; text: string }
  | {
      kind: "image";
      src: string;
      alt: string;
      width: number;
      height: number;
      caption?: string;
      /** Limita a largura, para capturas verticais como as de celular. */
      narrow?: boolean;
    }
  | { kind: "code"; language: string; code: string }
  | { kind: "stats"; items: readonly IDocStat[]; caption?: string }
  | { kind: "bars"; items: readonly IDocBar[]; caption?: string };

export interface IDocSection {
  slug: string;
  title: string;
  category: DocCategoryId;
  summary: string;
  status?: DocStatus;
  blocks: readonly DocBlock[];
}

export interface IDocCategory {
  id: DocCategoryId;
  title: string;
}

export interface IDocHeading {
  id: string;
  text: string;
}

export interface IDocNavGroup {
  category: IDocCategory;
  sections: readonly Pick<IDocSection, "slug" | "title" | "status">[];
}
