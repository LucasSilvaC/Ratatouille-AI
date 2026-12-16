import type { Metadata } from "next";
import { notFound } from "next/navigation";

import {
  defaultDocSlug,
  docSections,
  DocumentationPage,
  getDocumentationViewModel,
} from "@/features/documentation";

export const dynamicParams = false;

export function generateStaticParams() {
  return docSections
    .filter((section) => section.slug !== defaultDocSlug)
    .map((section) => ({ secao: section.slug }));
}

export async function generateMetadata(
  props: PageProps<"/documentacao/[secao]">,
): Promise<Metadata> {
  const { secao } = await props.params;
  const viewModel = getDocumentationViewModel(secao);
  return viewModel
    ? { title: `${viewModel.section.title} · Documentação`, description: viewModel.section.summary }
    : {};
}

export default async function DocumentationSectionPage(props: PageProps<"/documentacao/[secao]">) {
  const { secao } = await props.params;
  const viewModel = getDocumentationViewModel(secao);
  if (!viewModel) notFound();
  return <DocumentationPage viewModel={viewModel} />;
}
