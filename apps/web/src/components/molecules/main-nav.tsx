"use client";

import { ArrowRight, CalendarDays } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";

const items = [
  { href: "/#semana", path: "/", label: "Ver minha semana", Icon: CalendarDays },
  { href: "/formulario", path: "/formulario", label: "Meu perfil alimentar", Icon: ArrowRight },
] as const;

/** App-wide shortcuts; mirrors the home banner actions. */
export function MainNav() {
  const pathname = usePathname();
  return (
    <nav aria-label="Atalhos principais" className="flex flex-wrap items-center gap-1">
      {items.map(({ href, path, label, Icon }) => (
        <Link
          key={href}
          href={href}
          aria-current={pathname === path ? "page" : undefined}
          className="hover:bg-primary-soft hover:text-primary aria-[current]:bg-primary-soft aria-[current]:text-primary inline-flex min-h-11 items-center gap-2 rounded-full px-4 text-sm font-semibold transition-colors"
        >
          <Icon size={17} aria-hidden="true" />
          {label}
        </Link>
      ))}
    </nav>
  );
}
