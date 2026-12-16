"use client";

import Image from "next/image";
import Link from "next/link";

export function DemoHeader() {
  return (
    <header className="border-border bg-background border-b">
      <div className="flex flex-wrap items-center justify-between gap-4 p-4 md:px-8 md:py-6">
        <Link
          href="/documentacao/app"
          className="font-heading flex items-center gap-2 text-xl font-semibold"
        >
          <Image src="/brand/ratatouille-ai.svg" alt="" width={40} height={40} />
          RatatouilleAI
        </Link>
        <nav
          aria-label="Navegação da demonstração"
          className="flex flex-wrap items-center gap-4 text-sm font-semibold"
        >
          <Link href="/documentacao/app">Minha semana</Link>
          <Link href="/documentacao/app/formulario">Meu perfil alimentar</Link>
          <Link href="/documentacao">Documentação</Link>
        </nav>
      </div>
      <p className="bg-primary-soft text-foreground px-4 py-3 text-center text-sm">
        Demonstração: os cardápios usam os dados de um único usuário experimental. Alterações ficam
        apenas neste navegador.
      </p>
    </header>
  );
}
