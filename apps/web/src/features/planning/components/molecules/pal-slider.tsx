"use client";

import { Label } from "@/components/atoms/label";
import { faixaPal, PAL_FAIXAS } from "@/features/planning/model/catalog";
import { cn } from "@/lib/utils";

interface PalSliderProps {
  value: number;
  onChange: (value: number) => void;
  disabled?: boolean;
}

export function PalSlider({ value, onChange, disabled = false }: PalSliderProps) {
  const atual = faixaPal(value);

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <Label htmlFor="cadastro-pal">Nível de atividade física (PAL)</Label>
        <span className="text-herb text-sm font-semibold tabular-nums">
          {atual.nome} · PAL {value.toFixed(2)}
        </span>
      </div>
      <p id="cadastro-pal-hint" className="text-muted-foreground text-sm">
        Escala PAL da FAO/OMS (gasto diário ÷ metabolismo basal). Arraste até a descrição mais
        parecida com seu dia.
      </p>
      <input
        id="cadastro-pal"
        type="range"
        min={1.4}
        max={2.4}
        step={0.01}
        value={value}
        disabled={disabled}
        aria-describedby="cadastro-pal-hint cadastro-pal-desc"
        onChange={(event) => onChange(Number(event.target.value))}
        className="accent-herb h-2 w-full cursor-pointer rounded-lg"
      />
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        {PAL_FAIXAS.map((faixa) => {
          const ativa = faixa.nome === atual.nome;
          return (
            <div
              key={faixa.nome}
              className={cn(
                "rounded-lg border px-2.5 py-2 text-center text-xs transition-colors",
                ativa ? "border-herb bg-herb-soft text-foreground font-semibold" : "bg-card",
              )}
            >
              <div>{faixa.nome}</div>
              <div className="text-muted-foreground tabular-nums">
                {faixa.min.toFixed(2)}–{faixa.max.toFixed(2)}
              </div>
            </div>
          );
        })}
      </div>
      <p id="cadastro-pal-desc" className="text-muted-foreground text-xs">
        {atual.desc}
      </p>
    </div>
  );
}
