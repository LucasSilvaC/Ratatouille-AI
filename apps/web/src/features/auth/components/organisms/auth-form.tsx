"use client";

import { ArrowLeft, Eye, EyeOff, LockKeyhole, Mail, MailCheck, UserRound } from "lucide-react";
import Link from "next/link";

import { Button } from "@/components/atoms/button";
import { AuthField } from "@/features/auth/components/molecules/auth-field";
import { AuthMotion } from "@/features/auth/components/molecules/auth-motion";
import { useAuthForm } from "@/features/auth/view-models/use-auth-form";
import type { AuthMode } from "@/server/presentation/auth/account-action-state";

const copy = {
  login: {
    title: "Sua cozinha sentiu saudade!",
    description: "Entre na sua conta para acessar seu perfil.",
    submit: "Entrar",
    pending: "Entrando…",
  },
  register: {
    title: "Crie sua conta.",
    description: "Escolha um nome de usuário e use um e-mail ao qual você tem acesso.",
    submit: "Criar conta",
    pending: "Criando conta…",
  },
  recover: {
    title: "Redefina sua senha.",
    description: "Informe o e-mail da sua conta para receber um link de redefinição.",
    submit: "Enviar link",
    pending: "Enviando link…",
  },
};

const linkClass = "text-primary font-semibold underline underline-offset-4";

export function AuthForm({ mode, registered = false }: { mode: AuthMode; registered?: boolean }) {
  const model = useAuthForm(mode);
  const content = copy[mode];
  const error = model.state.status === "error" ? model.state : undefined;
  const recoverySent = model.state.status === "sent";

  return (
    <AuthMotion key={recoverySent ? "sent" : mode}>
      {recoverySent ? (
        <section className="grid gap-4" aria-live="polite">
          <MailCheck
            aria-hidden="true"
            className="bg-herb-soft text-herb size-12 rounded-2xl p-3"
          />
          <h1 className="text-[clamp(2rem,4.5vw,3rem)] tracking-tight">Confira seu e-mail</h1>
          <p className="text-muted-foreground">
            Se houver uma conta associada, você receberá um link para definir uma nova senha.
          </p>
          <Link href="/login" className={linkClass}>
            Voltar para entrar
          </Link>
        </section>
      ) : (
        <>
          <header className="mb-7 grid gap-2">
            <h1
              className="text-center text-[clamp(2rem,4.5vw,3rem)] leading-[1.1] tracking-tight"
              data-auth-title={mode}
            >
              {content.title}
            </h1>
            {mode !== "login" && <p className="text-muted-foreground">{content.description}</p>}
          </header>
          {registered && (
            <p className="bg-herb-soft text-herb mb-4 rounded-xl px-4 py-3 text-sm" role="status">
              Conta criada. Entre com seu nome de usuário e sua senha.
            </p>
          )}
          <form action={model.submit} className="grid gap-4" aria-busy={model.pending}>
            {error && (
              <p
                role="alert"
                className="bg-destructive/10 text-destructive rounded-xl px-4 py-3 text-sm"
              >
                {error.message}
              </p>
            )}
            {mode !== "recover" && (
              <AuthField
                icon={<UserRound />}
                id="username"
                name="username"
                label="Nome de usuário"
                placeholder={mode === "login" ? "Seu nome de usuário" : "Ex.: maria.silva"}
                autoComplete="username"
                autoCapitalize="none"
                value={model.username}
                onChange={(event) => model.setUsername(event.currentTarget.value)}
                maxLength={150}
                error={error?.fields?.username}
                required
              />
            )}
            {mode !== "login" && (
              <AuthField
                icon={<Mail />}
                id="email"
                name="email"
                label="E-mail"
                placeholder="voce@exemplo.com"
                type="email"
                autoComplete="email"
                value={model.email}
                onChange={(event) => model.setEmail(event.currentTarget.value)}
                maxLength={254}
                error={error?.fields?.email}
                required
              />
            )}
            {mode !== "recover" && (
              <AuthField
                icon={<LockKeyhole />}
                id="password"
                name="password"
                label="Senha"
                placeholder={mode === "login" ? "Sua senha" : "No mínimo 8 caracteres"}
                type={model.showPassword ? "text" : "password"}
                autoComplete={mode === "login" ? "current-password" : "new-password"}
                minLength={mode === "register" ? 8 : undefined}
                maxLength={1024}
                error={error?.fields?.password}
                required
                adornment={
                  <button
                    type="button"
                    aria-label={model.showPassword ? "Ocultar senha" : "Mostrar senha"}
                    onClick={model.togglePassword}
                    className="text-muted-foreground hover:text-foreground focus-visible:ring-ring absolute inset-y-0 right-0 grid w-12 place-items-center rounded-xl focus-visible:ring-2"
                  >
                    {model.showPassword ? (
                      <EyeOff size={19} aria-hidden="true" />
                    ) : (
                      <Eye size={19} aria-hidden="true" />
                    )}
                  </button>
                }
              />
            )}
            {mode === "login" && (
              <Link
                href="/redefinir-senha"
                className="justify-self-end font-semibold underline underline-offset-4"
              >
                Esqueci a senha
              </Link>
            )}
            <Button type="submit" disabled={model.pending} className="mt-1 min-h-13">
              {model.pending ? content.pending : content.submit}
            </Button>
          </form>
          <div className="text-muted-foreground mt-6 text-center">
            {mode === "login" && (
              <>
                <Link href="/cadastro" className={linkClass}>
                  Criar conta
                </Link>
              </>
            )}
            {mode === "register" && (
              <>
                Já tem uma conta?{" "}
                <Link href="/login" className={linkClass}>
                  Entrar
                </Link>
              </>
            )}
            {mode === "recover" && (
              <Link href="/login" className={`${linkClass} inline-flex items-center gap-2`}>
                <ArrowLeft size={16} aria-hidden="true" /> Voltar para entrar
              </Link>
            )}
          </div>
        </>
      )}
    </AuthMotion>
  );
}
