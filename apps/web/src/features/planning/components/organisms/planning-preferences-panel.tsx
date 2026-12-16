"use client";

import { X } from "lucide-react";
import Link from "next/link";

import { Button } from "@/components/atoms/button";
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/atoms/dialog";
import { LoadingIndicator } from "@/components/molecules/loading-indicator";
import { PlanningPreferenceForm } from "@/features/planning/components/molecules/planning-preference-form";
import { PlanningPreferencesSummary } from "@/features/planning/components/molecules/planning-preferences-summary";
import type { PlanningPreferencesViewModel } from "@/features/planning/view-models/use-planning-preferences";

export function PlanningPreferencesPanel({
  vm,
  disabled,
  canPrepare,
  onPrepare,
}: {
  vm: PlanningPreferencesViewModel;
  disabled: boolean;
  canPrepare: boolean;
  onPrepare: () => void;
}) {
  const { attachTitle, attachReview } = vm;
  return (
    <Dialog open={vm.open} onOpenChange={(open) => void vm.setOpen(open)}>
      <DialogTrigger asChild>
        <Button variant="outline" disabled={disabled} className="w-full sm:w-auto">
          Ajustar minhas preferências
        </Button>
      </DialogTrigger>
      <DialogContent
        className="flex max-w-4xl flex-col overflow-hidden p-0 wrap-anywhere sm:p-0"
        onEscapeKeyDown={(event) => {
          if (vm.busy) event.preventDefault();
        }}
      >
        <DialogHeader className="mb-0 shrink-0 border-b p-5 sm:p-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <DialogTitle ref={attachTitle} tabIndex={-1}>
              Ajustar minhas preferências
            </DialogTitle>
            <DialogClose asChild>
              <Button
                variant="outline"
                disabled={vm.busy}
                className="border-primary text-primary border-2 shadow-sm"
              >
                <X size={18} aria-hidden="true" /> Fechar preferências
              </Button>
            </DialogClose>
          </div>
          <DialogDescription>
            Veja o que já está fora do cardápio e escolha o que você quer evitar ou comer menos.
            Seus cuidados alimentares continuam protegidos.
          </DialogDescription>
        </DialogHeader>
        <div className="min-h-0 flex-1 overflow-y-auto p-5 sm:p-6">
          {vm.busy && <LoadingIndicator compact message="Atualizando preferências…" />}
          {vm.error && (
            <p role="alert" className="text-destructive mb-4 wrap-anywhere">
              {vm.error}
            </p>
          )}
          {vm.notice && (
            <p role="status" className="text-herb bg-herb-soft mb-4 rounded-xl p-3 text-sm">
              {vm.notice}
            </p>
          )}
          {!vm.snapshot && !vm.busy && (
            <div className="space-y-3 text-sm">
              <p>
                É preciso um planejamento com sessão ativa válida. Prepare ou gere um dia
                explicitamente para salvar preferências no perfil.
              </p>
              <Button variant="outline" onClick={() => void vm.reload()}>
                Carregar preferências novamente
              </Button>
              {canPrepare ? (
                <Button onClick={onPrepare}>Preparar planejamento do dia selecionado</Button>
              ) : (
                <Link href="/formulario" className="text-primary block underline">
                  Revisar perfil e preparar planejamento
                </Link>
              )}
              <p>
                Preparar um dia existente substitui suas opções e escolhas. Os demais dias serão
                preservados.
              </p>
            </div>
          )}
          {vm.snapshot && <PlanningPreferencesSummary vm={vm} />}
          {vm.snapshot && !vm.pending && <PlanningPreferenceForm vm={vm} />}
          {vm.pending && (
            <section
              aria-label="Revisão da preferência"
              className="bg-muted mt-5 space-y-4 rounded-xl p-4"
              tabIndex={-1}
              ref={attachReview}
            >
              <h3 className="text-lg">Revise antes de aplicar</h3>
              <p className="wrap-anywhere">
                <strong>{vm.pending.termo}</strong>:{" "}
                {vm.pending.ferramenta === "evitar_alimento"
                  ? "será vetado nas próximas gerações."
                  : "aparecerá com menor frequência, como preferência flexível. Não remove um veto existente."}
              </p>
              <p className="text-sm">
                Dias antigos precisarão ser regenerados por você. Nenhum dia será regenerado
                automaticamente.
              </p>
              <div className="flex flex-wrap gap-3">
                <Button disabled={vm.busy} onClick={() => void vm.confirm()}>
                  Aplicar preferência
                </Button>
                <Button variant="outline" disabled={vm.busy} onClick={vm.cancelReview}>
                  Cancelar alteração
                </Button>
              </div>
            </section>
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
}
