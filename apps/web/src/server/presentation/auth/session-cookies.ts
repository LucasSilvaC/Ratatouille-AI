import "server-only";

import { cookies } from "next/headers";
import { type NextResponse } from "next/server";

import type { Tokens } from "@/server/application/services/auth-service";

export const accessCookie = "ratatouille_access";
export const refreshCookie = "ratatouille_refresh";
const options = {
  httpOnly: true,
  secure: process.env.NODE_ENV === "production",
  sameSite: "lax",
  path: "/",
} as const;

export async function readSession() {
  const jar = await cookies();
  return { access: jar.get(accessCookie)?.value, refresh: jar.get(refreshCookie)?.value };
}

export function setSessionCookies(
  jar: Pick<NextResponse["cookies"], "set">,
  { access, refresh }: Tokens,
) {
  jar.set(accessCookie, access, { ...options, maxAge: 15 * 60 });
  if (refresh) jar.set(refreshCookie, refresh, { ...options, maxAge: 24 * 60 * 60 });
}

export async function writeSession(tokens: Tokens) {
  setSessionCookies(await cookies(), tokens);
}

export async function clearSession() {
  const jar = await cookies();
  jar.set(accessCookie, "", { ...options, maxAge: 0 });
  jar.set(refreshCookie, "", { ...options, maxAge: 0 });
}
