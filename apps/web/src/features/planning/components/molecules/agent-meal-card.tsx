"use client";

import { ArrowLeftRight, CheckCircle2 } from "lucide-react";

import { Alert } from "@/components/atoms/alert";
import { Button } from "@/components/atoms/button";
import { Card } from "@/components/atoms/card";
import { GRUPOS_ALIMENTO_MAP } from "@/features/planning/model/catalog";
import type {
  GrupoAlimento,
  RefeicaoChave,
  RefeicaoPlanejada,
} from "@/features/planning/model/planning.types";
import { cn } from "@/lib/utils";

interface AgentMealCardProps {
  refeicaoKey: RefeicaoChave;
  dataIso: string;
  meal: RefeicaoPlanejada;
  busy?: boolean;
  compact?: boolean;
  selectedOptionIndex: number;
  onSelectOptionView: (index: number) => void;
  onChooseOption: (posicao: number) => void;
  onOpenSubstitutes: (posicao: number, grupo: GrupoAlimento, originalLabel: string) => void;
}

export function AgentMealCard({
  meal,
  busy = false,
  compact = false,
  selectedOptionIndex,
  onSelectOptionView,
  onChooseOption,
  onOpenSubstitutes,
}: AgentMealCardProps) {
  const safeIndex = Math.min(selectedOptionIndex, Math.max(0, meal.opcoes.length - 1));
  const currentOption = meal.opcoes[safeIndex];
  const isChosen = meal.posicao_escolhida === safeIndex;

  return (
    <Card className="flex h-full flex-col gap-4 p-5">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b pb-3">
        <div>
          <h3 className="text-lg font-semibold">{meal.refeicao}</h3>
          <p className="text-muted-foreground text-xs tabular-nums">
            Meta: {Math.round(meal.metas.energia_kcal)} kcal · {Math.round(meal.metas.proteina_g)}g
            prot · {Math.round(meal.metas.fibra_g)}g fibra
          </p>
        </div>
        {meal.posicao_escolhida !== null && (
          <span className="bg-herb-soft text-herb inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-xs font-semibold">
            <CheckCircle2 className="size-3.5" aria-hidden="true" />
            Opção {meal.posicao_escolhida + 1} escolhida
          </span>
        )}
      </div>

      {meal.sem_opcoes_seguras || !currentOption ? (
        <Alert>
          <strong>Sem opções seguras encontradas.</strong>
          <p className="mt-1 text-xs">
            {meal.motivo ||
              "Nenhuma combinação atendeu às restrições informadas sem violar travas."}
          </p>
        </Alert>
      ) : (
        <>
          <div
            className="flex flex-wrap gap-1.5"
            role="group"
            aria-label={`Opções de ${meal.refeicao}`}
          >
            {meal.opcoes.map((_, index) => {
              const active = safeIndex === index;
              const chosen = meal.posicao_escolhida === index;
              return (
                <Button
                  key={index}
                  type="button"
                  size="sm"
                  variant={active ? "default" : "outline"}
                  className={cn(
                    "min-h-9 px-3 text-xs",
                    chosen && !active && "border-herb text-herb",
                  )}
                  onClick={() => onSelectOptionView(index)}
                >
                  Opção {index + 1}
                  {chosen ? " ✓" : ""}
                </Button>
              );
            })}
          </div>

          <ul className="space-y-2 text-sm">
            {currentOption.itens.map((item) => {
              const grupo = GRUPOS_ALIMENTO_MAP[item.grupo];
              return (
                <li
                  key={`${item.grupo}-${item.codigo}`}
                  className="bg-muted/60 flex items-center justify-between gap-2 rounded-xl px-3 py-2"
                >
                  <div className="min-w-0">
                    <span className="text-muted-foreground block text-[11px] font-semibold uppercase">
                      {item.grupo}
                    </span>
                    <span className="block truncate font-medium">{item.alimento}</span>
                    <span className="text-muted-foreground text-xs tabular-nums">
                      {Math.round(item.gramas)} g
                    </span>
                  </div>
                  {!compact && grupo && (
                    <Button
                      type="button"
                      size="sm"
                      variant="ghost"
                      className="min-h-8 shrink-0 px-2.5 text-xs"
                      disabled={busy}
                      onClick={() => onOpenSubstitutes(safeIndex, grupo, item.alimento)}
                      aria-label={`Trocar ${item.alimento}`}
                    >
                      <ArrowLeftRight className="size-3.5" aria-hidden="true" />
                      Trocar
                    </Button>
                  )}
                </li>
              );
            })}
          </ul>

          <div className="text-muted-foreground mt-auto space-y-2 border-t pt-3 text-xs tabular-nums">
            <div className="flex flex-wrap gap-x-3 gap-y-1">
              <span>{Math.round(currentOption.totais.energia_kcal)} kcal</span>
              <span>Prot: {currentOption.totais.proteina_g.toFixed(1)} g</span>
              <span>Carb: {currentOption.totais.carboidrato_g.toFixed(1)} g</span>
              <span>Gord: {currentOption.totais.gordura_g.toFixed(1)} g</span>
              <span>Fibra: {currentOption.totais.fibra_g.toFixed(1)} g</span>
              <span>Sódio: {Math.round(currentOption.totais.sodio_mg)} mg</span>
              {typeof currentOption.totais.ferro_mg === "number" && (
                <span>Ferro: {currentOption.totais.ferro_mg.toFixed(1)} mg</span>
              )}
              {typeof currentOption.totais.vit_b12_mcg === "number" && (
                <span>B12: {currentOption.totais.vit_b12_mcg.toFixed(2)} mcg</span>
              )}
            </div>
            {!compact && (
              <div className="flex items-center justify-between gap-2 pt-1">
                <span>Bem-estar: {currentOption.bem_estar.toFixed(2)}</span>
                <Button
                  type="button"
                  size="sm"
                  variant={isChosen ? "outline" : "mouse"}
                  className="min-h-9 px-3 text-xs"
                  disabled={busy || isChosen}
                  onClick={() => onChooseOption(safeIndex)}
                >
                  {isChosen ? "Opção confirmada" : `Escolher opção ${safeIndex + 1}`}
                </Button>
              </div>
            )}
          </div>
        </>
      )}
    </Card>
  );
}
