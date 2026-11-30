import { ArrowUpRight, ClipboardList, Leaf, Search } from "lucide-react";
import Link from "next/link";

import { AppHeader } from "@/components/organisms/app-header";

const destinations = [
  {
    href: "/ingredientes",
    title: "Ingredientes",
    description: "Consulte o catálogo de alimentos por nome, código ou classe.",
    icon: Leaf,
  },
  {
    href: "/formulario",
    title: "Formulário alimentar",
    description: "Informe suas preferências e restrições para montar seu cardápio semanal.",
    icon: ClipboardList,
  },
  {
    href: "/novos-ingredientes",
    title: "Novos ingredientes",
    description: "Busque produtos no Open Food Facts e confira a classificação NOVA.",
    icon: Search,
  },
];

export default function Home() {
  return (
    <>
      <AppHeader />
      <main className="app-main space-y-6">
        <section className="bg-herb-soft text-herb rounded-3xl px-6 py-10 sm:px-12 sm:py-16">
          <h1 className="max-w-xl text-4xl leading-tight font-semibold tracking-tight sm:text-6xl">
            Sua alimentação, do seu jeito.
          </h1>
          <p className="mt-4 max-w-lg text-base sm:text-lg">
            Planeje as refeições da semana e consulte informações sobre os produtos que você
            consome.
          </p>
        </section>
        <nav aria-label="Opções do aplicativo">
          <ul className="grid gap-4 md:grid-cols-3">
            {destinations.map(({ href, title, description, icon: Icon }) => (
              <li key={href}>
                <Link
                  href={href}
                  className="group bg-card hover:border-herb focus-visible:ring-ring flex h-full cursor-pointer flex-col gap-3 rounded-2xl border p-5 transition-colors focus-visible:ring-2 focus-visible:ring-offset-2 focus-visible:outline-none"
                >
                  <span className="text-herb flex items-center justify-between">
                    <Icon aria-hidden="true" className="bg-herb-soft size-11 rounded-xl p-2.5" />
                    <ArrowUpRight size={18} aria-hidden="true" />
                  </span>
                  <span className="group-hover:text-herb text-xl font-semibold">{title}</span>
                  <span className="text-muted-foreground text-sm">{description}</span>
                </Link>
              </li>
            ))}
          </ul>
        </nav>
      </main>
    </>
  );
}
