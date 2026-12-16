"use client";

import Link from "next/link";

import { Button } from "@/components/atoms/button";
import { AppHeader } from "@/components/organisms/app-header";
import { usePlannerSession } from "@/features/planner/providers/planner-provider";

export function AppShell({
  children,
  gallery = false,
}: {
  children: React.ReactNode;
  gallery?: boolean;
}) {
  const session = usePlannerSession();
  return (
    <>
      <a className="bg-card absolute -top-[100px] left-4 z-100 p-3 focus:top-4" href="#conteudo">
        Pular para o conteúdo
      </a>
      <AppHeader>
        {session.snapshot.profile && (
          <nav
            aria-label="Navegação principal"
            className="flex w-full flex-wrap items-center gap-2 md:w-auto"
          >
            <Link
              href="/formulario"
              onClick={() => session.setScreen("calendar")}
              className="hover:bg-primary-soft hover:text-primary aria-[current]:bg-primary-soft aria-[current]:text-primary rounded-xl p-3 text-sm/[1.55] font-semibold"
              aria-current={!gallery && session.screen === "calendar" ? "page" : undefined}
            >
              Meu cardápio
            </Link>
            <Link
              href="/formulario"
              onClick={session.editProfile}
              className="hover:bg-primary-soft hover:text-primary aria-[current]:bg-primary-soft aria-[current]:text-primary rounded-xl p-3 text-sm/[1.55] font-semibold"
              aria-current={!gallery && session.screen === "profile" ? "page" : undefined}
            >
              Meu perfil
            </Link>
          </nav>
        )}
      </AppHeader>
      <main
        id="conteudo"
        className="min-h-[70vh] px-4 pt-7 pb-10 outline-none md:px-8 md:pt-10 md:pb-16"
        tabIndex={-1}
      >
        {children}
      </main>
      <footer className="border-border text-muted-foreground flex flex-col gap-3 border-t px-4 py-6 text-[13px]/[1.55] md:px-8">
        <p>Dados fictícios e valores demonstrativos. Sem validação nutricional ou clínica.</p>
        <div className="flex flex-wrap items-center gap-4">
          <Button size="sm" variant="ghost" onClick={() => void session.reset()}>
            Restaurar demonstração
          </Button>
        </div>
        <p className="text-xs">
          As alterações ficam em memória nesta aba e são perdidas ao recarregar.
        </p>
      </footer>
    </>
  );
}
