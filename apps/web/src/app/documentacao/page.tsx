import type { Metadata } from "next";
import { notFound } from "next/navigation";

import {
  defaultDocSlug,
  DocumentationPage,
  getDocumentationViewModel,
} from "@/features/documentation";

export const metadata: Metadata = {
  title: "Documentação",
  description:
    "Documentação da solução multiagente RatatouilleAI: agentes, RAG, rede neural SOM, API e métricas.",
};

export default function DocumentationIndexPage() {
  const viewModel = getDocumentationViewModel(defaultDocSlug);
  if (!viewModel) notFound();
  return <DocumentationPage viewModel={viewModel} />;
}
