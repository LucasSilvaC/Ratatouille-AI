import type { Metadata } from "next";

import { AuthForm } from "@/features/auth/components/organisms/auth-form";

export const metadata: Metadata = { title: "Redefinir senha" };

export default function RecoverPage() {
  return <AuthForm mode="recover" />;
}
