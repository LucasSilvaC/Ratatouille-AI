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
    <nav
      aria-label="Atalhos principais"
      className="grid w-full grid-cols-2 items-center gap-1 sm:flex sm:w-auto sm:flex-wrap"
    >
      {items.map(({ href, path, label, Icon }) => (
        <Link
          key={href}
          href={href}
          aria-current={pathname === path ? "page" : undefined}
          className="hover:bg-primary-soft hover:text-primary aria-[current]:bg-primary-soft aria-[current]:text-primary inline-flex min-h-11 items-center justify-center gap-2 rounded-full px-2 py-2 text-center text-xs font-semibold transition-colors sm:px-4 sm:text-sm"
        >
          <Icon size={17} aria-hidden="true" />
          {label}
        </Link>
      ))}
    </nav>
  );
}
