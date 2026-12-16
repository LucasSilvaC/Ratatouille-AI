"use client";

import { PlanningProfileForm } from "@/features/planning/components/pages/planning-profile-form";
import { useDemoPageInput } from "@/features/planning-demo/view-models/use-demo-session";

export function DemoProfileForm() {
  const vm = useDemoPageInput();
  return (
    <main className="min-h-[70vh] overflow-x-clip px-4 pt-7 pb-10 outline-none md:px-8 md:pt-10 md:pb-16">
      <PlanningProfileForm initialData={vm.initialData} />
    </main>
  );
}
