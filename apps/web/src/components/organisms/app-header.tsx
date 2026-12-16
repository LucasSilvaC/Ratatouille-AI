import { LogOut } from "lucide-react";
import Image from "next/image";
import Link from "next/link";
import type { ReactNode } from "react";

import { Button } from "@/components/atoms/button";
import { HeaderMenu } from "@/components/molecules/header-menu";
import { MainNav } from "@/components/molecules/main-nav";
import { logoutAction } from "@/server/presentation/auth/account.action";

export function AppHeader({ children }: { children?: ReactNode }) {
  return (
    <header className="border-border bg-background border-b">
      <div className="flex flex-wrap items-center justify-between gap-3 p-4 md:gap-6 md:px-8 md:py-[22px]">
        <Link
          className='font-heading flex items-center gap-2 text-xl leading-[1.25] font-semibold tracking-[-1px] text-balance no-underline [font-variation-settings:"wdth"_88] sm:gap-3 sm:text-2xl md:text-[28px]'
          href="/"
          aria-label="RatatouilleAI, início"
        >
          <Image
            className="size-10 shrink-0 sm:size-12"
            src="/brand/ratatouille-ai.svg"
            alt=""
            width={48}
            height={48}
          />
          <span>
            Ratatouille<span className="text-primary">AI</span>
          </span>
        </Link>
        <HeaderMenu>
          <MainNav />
          {children}
          <form action={logoutAction}>
            <Button type="submit" variant="ghost" size="sm" className="cursor-pointer">
              <LogOut size={17} aria-hidden="true" />
              Sair da conta
            </Button>
          </form>
        </HeaderMenu>
      </div>
    </header>
  );
}
