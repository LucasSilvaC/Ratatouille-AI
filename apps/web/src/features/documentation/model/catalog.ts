import type { IDocCategory, IDocHeading, IDocNavGroup, IDocSection } from "./documentation.types";
import { agentSections } from "./sections/agents";
import { intelligenceSections } from "./sections/intelligence";
import { overviewSections } from "./sections/overview";
import { platformSections } from "./sections/platform";
import { qualitySections } from "./sections/quality";
import { screenSections } from "./sections/screens";

export const DOCS_BASE_PATH = "/documentacao";

const categories: readonly IDocCategory[] = [
  { id: "visao-geral", title: "Visão geral" },
  { id: "telas", title: "Telas do app" },
  { id: "agentes", title: "Agentes" },
  { id: "inteligencia", title: "Inteligência artificial" },
  { id: "plataforma", title: "Plataforma" },
  { id: "qualidade", title: "Qualidade e métricas" },
];

export const docSections: readonly IDocSection[] = [
  ...overviewSections,
  ...screenSections,
  ...agentSections,
  ...intelligenceSections,
  ...platformSections,
  ...qualitySections,
];

/** A primeira seção é a página inicial da documentação. */
export const defaultDocSlug = "introducao";

export function docHref(slug: string): string {
  return slug === defaultDocSlug ? DOCS_BASE_PATH : `${DOCS_BASE_PATH}/${slug}`;
}

export function findDocSection(slug: string): IDocSection | undefined {
  return docSections.find((section) => section.slug === slug);
}

export function categoryTitle(section: IDocSection): string {
  return categories.find((category) => category.id === section.category)?.title ?? "";
}

export function docNavigation(): IDocNavGroup[] {
  return categories.map((category) => ({
    category,
    sections: docSections
      .filter((section) => section.category === category.id)
      .map(({ slug, title, status }) => ({ slug, title, status })),
  }));
}

export function docHeadings(section: IDocSection): IDocHeading[] {
  return section.blocks.flatMap((block) =>
    block.kind === "heading" ? [{ id: block.id, text: block.text }] : [],
  );
}

export function docNeighbours(slug: string): {
  previous?: IDocSection;
  next?: IDocSection;
} {
  const index = docSections.findIndex((section) => section.slug === slug);
  return { previous: docSections[index - 1], next: docSections[index + 1] };
}
