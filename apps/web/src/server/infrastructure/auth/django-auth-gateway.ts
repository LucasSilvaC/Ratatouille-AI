import "server-only";

import { z } from "zod";

import { AuthApiError, type AuthGateway } from "@/server/application/services/auth-service";

const tokensSchema = z.object({ access: z.string().min(1), refresh: z.string().min(1) });
const accountSchema = z.object({ username: z.string(), nome: z.string().nullish() });
const errorsSchema = z.object({ fields: z.record(z.string(), z.array(z.string())).optional() });

async function request(path: string, options: { body?: object; token?: string } = {}) {
  const base = process.env.WEB_AUTH_API_URL || `http://localhost:${process.env.API_PORT || "8000"}`;
  const response = await fetch(new URL(`/api/${path}`, base), {
    method: options.body ? "POST" : "GET",
    headers: {
      Accept: "application/json",
      ...(options.body && { "Content-Type": "application/json" }),
      ...(options.token && { Authorization: `Bearer ${options.token}` }),
    },
    body: options.body && JSON.stringify(options.body),
    cache: "no-store",
    redirect: "error",
    signal: AbortSignal.timeout(8000),
  });

  if (!response.ok) {
    const payload: unknown = await response.json().catch(() => null);
    const error = errorsSchema.safeParse(payload);
    throw new AuthApiError(response.status, error.data?.fields);
  }
  return response;
}

function accountId(token: string): string {
  const payload = token.split(".")[1];
  if (!payload) throw new AuthApiError(401);
  try {
    const claims: unknown = JSON.parse(Buffer.from(payload, "base64url").toString("utf8"));
    const id = z.object({ user_id: z.union([z.string(), z.number()]) }).parse(claims).user_id;
    if (!/^[1-9]\d*$/.test(String(id))) throw new AuthApiError(401);
    return String(id);
  } catch {
    throw new AuthApiError(401);
  }
}

export const djangoAuthGateway: AuthGateway = {
  async login(input) {
    const response = await request("token/", { body: input });
    return tokensSchema.parse(await response.json());
  },
  async register(input) {
    await request("register/", { body: input });
  },
  async recover(email) {
    await request("redefinir_senha/", { body: { email } });
  },
  async refresh(token) {
    const response = await request("token/refresh/", { body: { refresh: token } });
    return tokensSchema.partial({ refresh: true }).parse(await response.json());
  },
  async account(token) {
    // O ID só seleciona a rota. O Django valida a assinatura, a vigência e a titularidade.
    const response = await request(`usuarios/${accountId(token)}/`, { token });
    return accountSchema.parse(await response.json());
  },
};
