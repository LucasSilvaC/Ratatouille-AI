import { type NextRequest, NextResponse } from "next/server";

import { AuthApiError } from "@/server/application/services/auth-service";
import { authService } from "@/server/auth-composition";
import {
  accessCookie,
  refreshCookie,
  setSessionCookies,
} from "@/server/presentation/auth/session-cookies";

const publicPaths = new Set(["/login", "/cadastro", "/redefinir-senha"]);
const publicPrefixes = ["/documentacao"];

function isPublicPath(pathname: string) {
  return (
    publicPaths.has(pathname) ||
    publicPrefixes.some((prefix) => pathname === prefix || pathname.startsWith(`${prefix}/`))
  );
}

function sessionRejected(error: unknown) {
  return error instanceof AuthApiError && [400, 401, 403, 404].includes(error.status);
}

function privateResponse(response: NextResponse) {
  response.headers.set("Cache-Control", "private, no-store");
  return response;
}

export async function proxy(request: NextRequest) {
  if (isPublicPath(request.nextUrl.pathname)) return NextResponse.next();

  const login = () => privateResponse(NextResponse.redirect(new URL("/login", request.url), 303));
  const unavailable = () =>
    new NextResponse("O serviço de autenticação está temporariamente indisponível.", {
      status: 503,
      headers: { "Cache-Control": "no-store", "Content-Type": "text/plain; charset=utf-8" },
    });
  const refresh = request.cookies.get(refreshCookie)?.value;
  if (!refresh) return login();

  const access = request.cookies.get(accessCookie)?.value;
  if (access) {
    try {
      await authService.account(access);
      return privateResponse(NextResponse.next());
    } catch (error) {
      if (!sessionRejected(error)) return unavailable();
    }
  }

  try {
    const tokens = await authService.renew(refresh);
    request.cookies.set(accessCookie, tokens.access);
    if (tokens.refresh) request.cookies.set(refreshCookie, tokens.refresh);
    const response = NextResponse.next({ request: { headers: request.headers } });
    setSessionCookies(response.cookies, tokens);
    return privateResponse(response);
  } catch (error) {
    if (!sessionRejected(error)) return unavailable();
    const response = login();
    response.cookies.delete(accessCookie);
    response.cookies.delete(refreshCookie);
    return response;
  }
}

export const config = {
  matcher: ["/((?!_next/static/|_next/image$|brand/|illustrations/|docs/|favicon\\.ico$).*)"],
};
