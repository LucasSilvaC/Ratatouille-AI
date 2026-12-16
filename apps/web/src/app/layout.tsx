import type { Metadata } from "next";

import "./globals.css";
import "./loading.css";
import "./auth-kitchen.css";

export const metadata: Metadata = {
  title: { default: "RatatouilleAI", template: "%s | RatatouilleAI" },
  applicationName: "RatatouilleAI",
  description: "Planejamento alimentar regional conectado à API e ao agente Planejador.",
};

interface IRootLayoutProps {
  children: React.ReactNode;
}

export default function RootLayout({ children }: IRootLayoutProps): React.ReactElement {
  return (
    <html lang="pt-BR">
      <body>{children}</body>
    </html>
  );
}
