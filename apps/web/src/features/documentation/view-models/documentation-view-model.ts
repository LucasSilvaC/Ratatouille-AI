import {
  categoryTitle,
  docHeadings,
  docNavigation,
  docNeighbours,
  findDocSection,
} from "@/features/documentation/model/catalog";
import type {
  IDocHeading,
  IDocNavGroup,
  IDocSection,
} from "@/features/documentation/model/documentation.types";
import { buildDocSearchIndex, type IDocSearchEntry } from "@/features/documentation/model/search";

export interface IDocumentationViewModel {
  section: IDocSection;
  categoryTitle: string;
  navigation: IDocNavGroup[];
  headings: IDocHeading[];
  searchIndex: IDocSearchEntry[];
  previous?: IDocSection;
  next?: IDocSection;
}

/**
 * Prepara os dados de uma página da documentação. O conteúdo é estático, então o
 * ViewModel roda no servidor e não precisa de estado React.
 */
export function getDocumentationViewModel(slug: string): IDocumentationViewModel | undefined {
  const section = findDocSection(slug);
  if (!section) return undefined;
  return {
    section,
    categoryTitle: categoryTitle(section),
    navigation: docNavigation(),
    headings: docHeadings(section),
    searchIndex: buildDocSearchIndex(),
    ...docNeighbours(slug),
  };
}
