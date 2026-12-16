import type { Metadata } from "next";

import { AuthForm } from "@/features/auth/components/organisms/auth-form";

export const metadata: Metadata = { title: "Entrar" };

export default async function LoginPage({
  searchParams,
}: {
  searchParams: Promise<{ cadastro?: string | string[] }>;
}) {
  const { cadastro } = await searchParams;
  return <AuthForm mode="login" registered={cadastro === "ok"} />;
}
