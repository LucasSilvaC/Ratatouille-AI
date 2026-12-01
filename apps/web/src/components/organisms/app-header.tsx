import { LogOut } from "lucide-react";
import Image from "next/image";
import Link from "next/link";
import type { ReactNode } from "react";

import { Button } from "@/components/atoms/button";
import { logoutAction } from "@/server/presentation/auth/account.action";

export function AppHeader({ children }: { children?: ReactNode }) {
  return (
    <header className="app-topbar">
      <div className="app-topbar-inner">
        <Link className="brand" href="/" aria-label="RatatouilleAI, início">
          <Image
            className="brand-symbol"
            src="/brand/ratatouille-ai.svg"
            alt=""
            width={48}
            height={48}
          />
          <span>
            Ratatouille<span className="text-primary">AI</span>
          </span>
        </Link>
        <div className="flex flex-wrap items-center gap-2">
          {children}
          <form action={logoutAction}>
            <Button type="submit" variant="ghost" size="sm" className="cursor-pointer">
              <LogOut size={17} aria-hidden="true" />
              Sair da conta
            </Button>
          </form>
        </div>
      </div>
    </header>
  );
}
