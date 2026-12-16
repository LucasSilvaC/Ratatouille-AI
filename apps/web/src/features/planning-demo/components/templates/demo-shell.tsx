"use client";

import type { ReactNode } from "react";

import { LoadingIndicator } from "@/components/molecules/loading-indicator";
import { PlanningRuntimeContext } from "@/features/planning/view-models/planning-runtime";
import { DemoHeader } from "@/features/planning-demo/components/organisms/demo-header";
import {
  DemoRepositoryContext,
  useDemoSession,
} from "@/features/planning-demo/view-models/use-demo-session";

export function DemoShell({ children }: { children: ReactNode }) {
  const vm = useDemoSession();
  return (
    <>
      <DemoHeader />
      {vm.error && (
        <p role="alert" className="bg-warning-soft m-4 rounded-xl p-4">
          {vm.error}
        </p>
      )}
      {vm.repository ? (
        <PlanningRuntimeContext.Provider
          value={{ actions: vm.repository.actions, basePath: "/documentacao/app", isDemo: true }}
        >
          <DemoRepositoryContext.Provider key={vm.revision} value={vm.repository}>
            {children}
          </DemoRepositoryContext.Provider>
        </PlanningRuntimeContext.Provider>
      ) : (
        !vm.error && <LoadingIndicator message="Abrindo demonstração…" />
      )}
    </>
  );
}
