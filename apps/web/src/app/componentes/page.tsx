import type { Metadata } from "next";

import { ComponentGallery } from "@/features/planner/components/pages/component-gallery";
import { PlannerProvider } from "@/features/planner/providers/planner-provider";

export const metadata: Metadata = { title: "Componentes da interface" };

export default function ComponentsPage() {
  return (
    <PlannerProvider>
      <ComponentGallery />
    </PlannerProvider>
  );
}
