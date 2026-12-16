"use client";

import { PlanningHome } from "@/features/planning/components/pages/planning-home";
import { useDemoPageInput } from "@/features/planning-demo/view-models/use-demo-session";

export function DemoHome() {
  const vm = useDemoPageInput();
  return <PlanningHome initialData={vm.initialData} username={null} today={vm.today} />;
}
