"use client";

import { Alert } from "@/components/atoms/alert";
import { Card } from "@/components/atoms/card";
import { DISCLAIMER_ALERGIA } from "@/features/planning/model/catalog";
import type {
  AvaliacaoGuardiao,
  EntradaPlanejador,
  MetasPerfil,
} from "@/features/planning/model/planning.types";
import { cn } from "@/lib/utils";

interface GuardianSummaryCardProps {
  preview: AvaliacaoGuardiao & { entrada: EntradaPlanejador | null };
  savedMetas: MetasPerfil | null;
}

const statusStyles = {
  ATENDE: "text-[var(--herb)]",
  PARCIAL: "text-[var(--warning)]",
  BLOQUEIA: "text-[var(--danger)]",
} as const;

export function GuardianSummaryCard({ preview, savedMetas }: GuardianSummaryCardProps) {
  return (
    <aside className="space-y-4 lg:sticky lg:top-6">
      <Card className="space-y-4 p-5">
        <div className="flex items-center justify-between gap-2">
          <h2 className="text-lg font-semibold">Guardião (prévia ao vivo)</h2>
          <span className={cn("text-sm font-bold", statusStyles[preview.status])}>
            {preview.status}
          </span>
        </div>

        <p className="text-muted-foreground text-xs">
          Idade: {preview.idade} anos · Faixa PAL: {preview.pal_faixa}
        </p>

        {savedMetas && (
          <div className="bg-herb-soft text-herb rounded-xl p-3 text-sm">
            <strong>Meta diária salva:</strong> {savedMetas.energia_dia_kcal} kcal (
            {savedMetas.metodo})
          </div>
        )}

        {preview.motivos.length > 0 && (
          <ul className="list-disc space-y-1 pl-5 text-sm">
            {preview.motivos.map((motivo) => (
              <li key={motivo}>{motivo}</li>
            ))}
          </ul>
        )}

        {preview.avisos.length > 0 && (
          <div className="space-y-2 border-t pt-3">
            <h3 className="text-xs font-semibold tracking-wide uppercase">Avisos do cadastro</h3>
            <ul className="text-muted-foreground list-disc space-y-1 pl-5 text-xs">
              {preview.avisos.map((aviso) => (
                <li key={aviso}>{aviso}</li>
              ))}
            </ul>
          </div>
        )}

        <details className="border-t pt-3">
          <summary className="cursor-pointer text-xs font-semibold">
            JSON de entrada do Planejador
          </summary>
          <pre className="bg-muted mt-2 max-h-64 overflow-auto rounded-lg p-3 text-xs whitespace-pre-wrap">
            {JSON.stringify(preview.entrada ?? { bloqueado: true }, null, 2)}
          </pre>
        </details>
      </Card>

      <Alert className="text-xs">{DISCLAIMER_ALERGIA}</Alert>
    </aside>
  );
}
