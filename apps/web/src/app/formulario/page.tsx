import type { Metadata } from "next";

import { AppHeader } from "@/components/organisms/app-header";
import { PlanningProfileForm } from "@/features/planning";
import { loadInitialPlanningWorkspace } from "@/server/planning-loader";

export const metadata: Metadata = { title: "Formulário alimentar" };

export default async function FormPage() {
  const initialData = await loadInitialPlanningWorkspace();

  return (
    <>
      <AppHeader />
      <main className="min-h-[70vh] px-4 pt-7 pb-10 outline-none md:px-8 md:pt-10 md:pb-16">
        <PlanningProfileForm initialData={initialData} />
      </main>
    </>
  );
}
