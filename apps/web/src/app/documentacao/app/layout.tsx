import type { Metadata } from "next";
import type { ReactNode } from "react";

import { DemoShell } from "@/features/planning-demo/components/templates/demo-shell";

export const metadata: Metadata = {
  title: "Demonstração do app",
  robots: { index: false, follow: false },
};

export default function DemoLayout({ children }: { children: ReactNode }) {
  return <DemoShell>{children}</DemoShell>;
}
