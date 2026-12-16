import "server-only";

import { redirect } from "next/navigation";

import { authService } from "@/server/auth-composition";
import { readSession } from "@/server/presentation/auth/session-cookies";

export async function requireSession() {
  const { access, refresh } = await readSession();
  if (!access || !refresh) redirect("/login");
  const account = await authService.account(access).catch(() => null);
  if (!account) redirect("/login");
}
