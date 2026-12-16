"use server";

import { redirect } from "next/navigation";
import { z } from "zod";

import { AuthApiError } from "@/server/application/services/auth-service";
import { authService } from "@/server/auth-composition";
import {
  type AuthField,
  type AuthFormState,
  type AuthMode,
} from "@/server/presentation/auth/account-action-state";
import { clearSession, writeSession } from "@/server/presentation/auth/session-cookies";

const fields = ["username", "email", "password"] as const;
const email = z.string().trim().min(1, "Informe seu e-mail.").max(254);
const login = z.object({
  username: z.string().trim().min(1, "Informe seu nome de usuário.").max(150),
  password: z.string().min(1, "Informe sua senha.").max(1024),
});
const register = login.extend({
  email,
  password: z.string().min(8, "Use pelo menos 8 caracteres.").max(1024),
});
const recover = z.object({ email });
const submission = z.discriminatedUnion("mode", [
  login.extend({ mode: z.literal("login") }),
  register.extend({ mode: z.literal("register") }),
  recover.extend({ mode: z.literal("recover") }),
]);
const unavailable = "O serviço de conta está indisponível. Tente novamente em instantes.";

function apiError(error: unknown, mode: AuthMode): AuthFormState {
  if (!(error instanceof AuthApiError)) return { status: "error", message: unavailable };
  if (error.status === 429) {
    return { status: "error", message: "Muitas tentativas. Aguarde antes de tentar novamente." };
  }
  if (mode === "login" && [400, 401].includes(error.status)) {
    return { status: "error", message: "Nome de usuário ou senha incorretos." };
  }
  if (mode === "register" && error.status === 403) {
    return { status: "error", message: "O cadastro do piloto é feito por convite." };
  }
  if (error.status === 400) {
    const messages: Record<AuthField, string> = {
      username: error.fields.username?.includes("unique")
        ? "Este nome de usuário já está em uso."
        : "Use letras, números ou os caracteres @ . + - _.",
      email: "Informe um e-mail válido.",
      password:
        "Escolha uma senha com pelo menos 8 caracteres, difícil de adivinhar e diferente do seu usuário.",
    };
    return {
      status: "error",
      message: "Confira os dados e tente novamente.",
      fields: Object.fromEntries(
        fields.filter((field) => error.fields[field]).map((field) => [field, messages[field]]),
      ),
    };
  }
  return { status: "error", message: unavailable };
}

async function submit(mode: AuthMode, formData: FormData): Promise<AuthFormState> {
  const input = Object.fromEntries(fields.map((field) => [field, formData.get(field)]));
  const parsed = submission.safeParse({ ...input, mode });
  if (!parsed.success) {
    return {
      status: "error",
      message: "Confira os campos indicados.",
      fields: Object.fromEntries(
        parsed.error.issues.map(({ path, message }) => [path[0], message]),
      ),
    };
  }

  try {
    const data = parsed.data;
    if (data.mode === "recover") {
      await authService.recover(data.email);
      return { status: "sent" };
    }
    const { username, password } = data;
    if (data.mode === "register")
      await authService.register({ username, password, email: data.email });
    else await writeSession(await authService.login({ username, password }));
  } catch (error) {
    return apiError(error, mode);
  }

  redirect(mode === "register" ? "/login?cadastro=ok" : "/");
}

export async function loginAction(_: AuthFormState, formData: FormData): Promise<AuthFormState> {
  return submit("login", formData);
}

export async function registerAction(_: AuthFormState, formData: FormData): Promise<AuthFormState> {
  return submit("register", formData);
}

export async function recoverAction(_: AuthFormState, formData: FormData): Promise<AuthFormState> {
  return submit("recover", formData);
}

export async function logoutAction() {
  await clearSession();
  redirect("/login");
}
