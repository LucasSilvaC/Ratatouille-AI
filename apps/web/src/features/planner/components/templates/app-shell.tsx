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
      <a className="skip-link" href="#conteudo">
        Pular para o conteúdo
      </a>
      <AppHeader>
        {session.snapshot.profile && (
          <nav aria-label="Navegação principal" className="flex flex-wrap items-center gap-2">
            <Link
              href="/formulario"
              onClick={() => session.setScreen("calendar")}
              className="nav-link"
              aria-current={!gallery && session.screen === "calendar" ? "page" : undefined}
            >
              Meu cardápio
            </Link>
            <Link
              href="/formulario"
              onClick={session.editProfile}
              className="nav-link"
              aria-current={!gallery && session.screen === "profile" ? "page" : undefined}
            >
              Meu perfil
            </Link>
          </nav>
        )}
      </AppHeader>
      <main id="conteudo" className="app-main" tabIndex={-1}>
        {children}
      </main>
      <footer className="app-footer">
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
