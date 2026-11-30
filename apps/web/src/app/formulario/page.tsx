import type { Metadata } from "next";

import { PlannerApp } from "@/features/planner/components/pages/planner-app";

export const metadata: Metadata = { title: "Formulário alimentar" };

export default function FormPage() {
  return <PlannerApp />;
}
