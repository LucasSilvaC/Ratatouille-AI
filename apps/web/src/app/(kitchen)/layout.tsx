import Image from "next/image";
import Link from "next/link";
import type { ReactNode } from "react";

export default function KitchenLayout({ children }: { children: ReactNode }) {
  return (
    <main className="kitchen-entry">
      <div className="kitchen-entry__room" aria-hidden="true">
        <div className="kitchen-entry__scene">
          <span className="kitchen-entry__vine kitchen-entry__vine--left" />
          <span className="kitchen-entry__vine kitchen-entry__vine--right" />
        </div>
      </div>
      <section className="kitchen-entry__card">
        <Link href="/" aria-label="RatatouilleAI, in?cio" className="kitchen-entry__brand">
          <Image src="/brand/ratatouille-ai.svg" alt="" width={72} height={72} />
          RatatouilleAI
        </Link>
        {children}
      </section>
      <div className="kitchen-entry__chef" aria-hidden="true" />
    </main>
  );
}
