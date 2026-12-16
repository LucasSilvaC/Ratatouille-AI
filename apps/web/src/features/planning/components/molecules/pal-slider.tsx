"use client";

import type { CSSProperties } from "react";

import { Label } from "@/components/atoms/label";
import {
  ACTIVITY_LEVEL_TONES,
  ActivityLevelIcon,
} from "@/features/planning/components/atoms/activity-level-icon";
import { ActivityLevelStation } from "@/features/planning/components/molecules/activity-level-station";
import {
  faixaPal,
  PAL_FAIXAS,
  PAL_MAX,
  PAL_MIN,
  percentualPal,
  valorCentralPal,
} from "@/features/planning/model/catalog";

import "./pal-slider.css";

interface PalSliderProps {
  value: number;
  onChange: (value: number) => void;
  disabled?: boolean;
}

/** Activity scale: a colored meter that fills as the user moves from resting to vigorous. */
export function PalSlider({ value, onChange, disabled = false }: PalSliderProps) {
  const atual = faixaPal(value);
  const atualIndex = PAL_FAIXAS.indexOf(atual);
  const tone = ACTIVITY_LEVEL_TONES[atual.atividade];
  const meterStyle = {
    "--pal-pct": `${percentualPal(value)}%`,
    "--level": tone.color,
    "--level-ink": tone.ink,
  } as CSSProperties;

  return (
    <div className="space-y-4" style={meterStyle}>
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <Label htmlFor="cadastro-pal">Nível de atividade física</Label>
        <span className="text-sm font-semibold text-[var(--level-ink)]">{atual.nome}</span>
      </div>
      <p id="cadastro-pal-hint" className="text-muted-foreground text-sm">
        Arraste ou toque na faixa mais parecida com o seu dia a dia.
      </p>

      <div className="pal-meter relative mx-5 h-12">
        <div
          className="bg-muted absolute inset-x-0 top-1/2 h-3 -translate-y-1/2 rounded-full"
          aria-hidden="true"
        >
          <div className="pal-meter__fill absolute inset-0 rounded-full" />
          {PAL_FAIXAS.slice(1).map((faixa) => (
            <span
              key={faixa.atividade}
              className="bg-card absolute inset-y-0 w-0.5"
              style={{ left: `${percentualPal(faixa.min)}%` }}
            />
          ))}
        </div>
        <input
          id="cadastro-pal"
          type="range"
          min={PAL_MIN}
          max={PAL_MAX}
          step={0.01}
          value={value}
          disabled={disabled}
          aria-valuetext={atual.nome}
          aria-describedby="cadastro-pal-hint cadastro-pal-desc"
          onChange={(event) => onChange(Number(event.target.value))}
          className="pal-meter__input absolute inset-y-0 -left-5 w-[calc(100%+2.5rem)] cursor-pointer opacity-0 disabled:cursor-not-allowed"
        />
        <div className="pal-meter__track pointer-events-none absolute inset-0" aria-hidden="true">
          <span className="pal-meter__thumb bg-card absolute top-1/2 left-0 grid size-10 place-items-center rounded-full border-2 border-[var(--level)] text-[var(--level-ink)] shadow-[var(--shadow-panel)]">
            <ActivityLevelIcon key={atual.atividade} level={atual.atividade} animated size={20} />
          </span>
        </div>
      </div>

      <div
        role="group"
        aria-label="Faixas de atividade física"
        className="grid grid-cols-2 gap-2 sm:grid-cols-4"
      >
        {PAL_FAIXAS.map((faixa, index) => (
          <ActivityLevelStation
            key={faixa.atividade}
            level={faixa.atividade}
            label={faixa.nome}
            state={index === atualIndex ? "active" : index < atualIndex ? "reached" : "ahead"}
            disabled={disabled}
            onSelect={() => onChange(valorCentralPal(faixa))}
          />
        ))}
      </div>

      <p
        key={atual.atividade}
        id="cadastro-pal-desc"
        aria-live="polite"
        className="pal-meter__desc text-muted-foreground text-sm"
      >
        {atual.desc}
      </p>
    </div>
  );
}
