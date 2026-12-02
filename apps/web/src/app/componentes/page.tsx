import type { Metadata } from "next";

import { ComponentGallery } from "@/features/planner/components/pages/component-gallery";

export const metadata: Metadata = { title: "Componentes da interface" };

export default function ComponentsPage() {
  return <ComponentGallery />;
}
