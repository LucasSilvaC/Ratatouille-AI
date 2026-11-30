import type { Metadata } from "next";

import { PlannerProvider } from "@/features/planner/providers/planner-provider";

import "./globals.css";
import "./loading.css";
import "./auth-kitchen.css";

export const metadata: Metadata = {
  title: { default: "RatatouilleAI", template: "%s | RatatouilleAI" },
  applicationName: "RatatouilleAI",
  description: "Planejamento alimentar regional. Demonstração local com dados fictícios.",
};

interface IRootLayoutProps {
  children: React.ReactNode;
}

export default function RootLayout({ children }: IRootLayoutProps): React.ReactElement {
  return (
    <html lang="pt-BR">
      <body>
        <PlannerProvider>{children}</PlannerProvider>
      </body>
    </html>
  );
}
