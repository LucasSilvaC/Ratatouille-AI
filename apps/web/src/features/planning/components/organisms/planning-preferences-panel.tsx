"use client";

import Link from "next/link";

import { Button } from "@/components/atoms/button";
import { Dialog, DialogClose, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger } from "@/components/atoms/dialog";
import { Input } from "@/components/atoms/input";
import { Label } from "@/components/atoms/label";
import { LoadingIndicator } from "@/components/molecules/loading-indicator";
import { PlanningPreferencesSummary } from "@/features/planning/components/molecules/planning-preferences-summary";
import type { PlanningPreferencesViewModel } from "@/features/planning/view-models/use-planning-preferences";

export function PlanningPreferencesPanel({ vm, disabled, canPrepare, onPrepare }: {
  vm: PlanningPreferencesViewModel;
  disabled: boolean;
  canPrepare: boolean;
  onPrepare: () => void;
}) {
  return (
    <Dialog open={vm.open} onOpenChange={(open) => void vm.setOpen(open)}>
      <DialogTrigger asChild>
        <Button variant="outline" disabled={disabled}>Ajustar minhas preferências</Button>
      </DialogTrigger>
      <DialogContent className="md:top-4 md:right-4 md:bottom-4 md:left-auto md:max-h-none md:w-full md:max-w-lg md:translate-x-0 md:translate-y-0" onEscapeKeyDown={(event) => { if (vm.busy) event.preventDefault(); }}>
        <DialogHeader>
          <DialogTitle ref={vm.titleRef} tabIndex={-1}>Ajustar minhas preferências</DialogTitle>
          <DialogDescription>Evite um alimento ou ajuste sua frequência. Restrições obrigatórias e faixas nutricionais são preservadas.</DialogDescription>
        </DialogHeader>
        {vm.busy && <LoadingIndicator compact message="Atualizando preferências…" />}
        {vm.error && <p role="alert" className="text-destructive mb-4 wrap-anywhere">{vm.error}</p>}
        {vm.notice && <p role="status" className="text-herb bg-herb-soft mb-4 rounded-xl p-3 text-sm">{vm.notice}</p>}
        {!vm.snapshot && !vm.busy && (
          <div className="space-y-3 text-sm">
            <p>É preciso um planejamento com sessão ativa válida. Prepare ou gere um dia explicitamente para salvar preferências no perfil.</p>
            <Button variant="outline" onClick={() => void vm.reload()}>Carregar preferências novamente</Button>
            {canPrepare ? <Button onClick={onPrepare}>Preparar planejamento do dia selecionado</Button> : <Link href="/formulario" className="text-primary block underline">Revisar perfil e preparar planejamento</Link>}
            <p>Preparar um dia existente substitui suas opções e escolhas. Os demais dias serão preservados.</p>
          </div>
        )}
        {vm.snapshot && <PlanningPreferencesSummary vm={vm} />}
        {vm.snapshot && !vm.pending && (
          <form className="mt-6 space-y-4 border-t pt-5" onSubmit={(event) => { event.preventDefault(); vm.review(); }}>
            <fieldset disabled={vm.busy} className="space-y-3">
              <legend className="mb-3 font-semibold">O que você deseja ajustar?</legend>
              <label className="flex min-h-11 items-center gap-2"><input type="radio" name="preference-kind" checked={vm.tool === "evitar_alimento"} onChange={() => vm.setTool("evitar_alimento")} />Evitar um alimento (veto)</label>
              <label className="flex min-h-11 items-center gap-2"><input type="radio" name="preference-kind" checked={vm.tool === "preferir_menos"} onChange={() => vm.setTool("preferir_menos")} />Ver um alimento com menor frequência</label>
              <Label htmlFor="preference-food">Alimento (obrigatório)</Label>
              <Input ref={vm.inputRef} id="preference-food" value={vm.term} onChange={(event) => vm.setTerm(event.target.value)} minLength={2} maxLength={40} required autoComplete="off" placeholder="Ex.: banana" aria-describedby="preference-help" />
              <p id="preference-help" className="text-muted-foreground text-sm">Use o nome do alimento. Ver menos continua permitindo o alimento; evitar impede sua inclusão.</p>
              <Button type="submit">Revisar alteração</Button>
            </fieldset>
          </form>
        )}
        {vm.pending && (
          <section aria-label="Revisão da preferência" className="bg-muted mt-5 space-y-4 rounded-xl p-4" tabIndex={-1} ref={vm.reviewRef}>
            <h3 className="text-lg">Revise antes de aplicar</h3>
            <p className="wrap-anywhere"><strong>{vm.pending.termo}</strong>: {vm.pending.ferramenta === "evitar_alimento" ? "será vetado nas próximas gerações." : "aparecerá com menor frequência, como preferência flexível. Não remove um veto existente."}</p>
            <p className="text-sm">Dias antigos precisarão ser regenerados por você. Nenhum dia será regenerado automaticamente.</p>
            <div className="flex flex-wrap gap-3">
              <Button disabled={vm.busy} onClick={() => void vm.confirm()}>Aplicar preferência</Button>
              <Button variant="outline" disabled={vm.busy} onClick={vm.cancelReview}>Cancelar alteração</Button>
            </div>
          </section>
        )}
        <p className="text-muted-foreground mt-6 text-xs">Conversa por IA não incluída neste painel. Os controles funcionam sem LLM. Escolhas e trocas continuam no planejamento diário.</p>
        <DialogClose asChild><Button variant="ghost" disabled={vm.busy} className="mt-4">Fechar preferências</Button></DialogClose>
      </DialogContent>
    </Dialog>
  );
}
