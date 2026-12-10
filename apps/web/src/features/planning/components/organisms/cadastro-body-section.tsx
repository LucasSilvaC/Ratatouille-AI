"use client";

import { Ruler } from "lucide-react";

import { Checkbox } from "@/components/atoms/checkbox";
import { Input } from "@/components/atoms/input";
import { Label } from "@/components/atoms/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/atoms/select";
import { FormField } from "@/features/planning/components/molecules/form-field";
import { FormSection } from "@/features/planning/components/molecules/form-section";
import type { CadastroForm, SexoBiologico } from "@/features/planning/model/planning.types";

interface CadastroBodySectionProps {
  form: CadastroForm;
  busy: boolean;
  onChangeForm: (next: CadastroForm) => void;
}

function parseMeasure(value: string): number {
  return Number.parseFloat(value) || 0;
}

export function CadastroBodySection({ form, busy, onChangeForm }: CadastroBodySectionProps) {
  return (
    <FormSection
      id="cadastro-corpo"
      icon={Ruler}
      title="Dados corporais"
      description="Usados para estimar seu gasto de energia diário."
    >
      <div className="grid gap-4 sm:grid-cols-3">
        <FormField id="cadastro-altura" label="Altura (m)">
          <Input
            id="cadastro-altura"
            type="number"
            inputMode="decimal"
            step="0.01"
            min={1}
            max={2.5}
            required
            disabled={busy}
            className="tabular-nums"
            value={Number.isFinite(form.altura) ? form.altura : ""}
            onChange={(event) =>
              onChangeForm({ ...form, altura: parseMeasure(event.target.value) })
            }
          />
        </FormField>

        <FormField id="cadastro-peso" label="Peso (kg)">
          <Input
            id="cadastro-peso"
            type="number"
            inputMode="decimal"
            step="0.1"
            min={30}
            max={300}
            required
            disabled={busy}
            className="tabular-nums"
            value={Number.isFinite(form.peso) ? form.peso : ""}
            onChange={(event) => onChangeForm({ ...form, peso: parseMeasure(event.target.value) })}
          />
        </FormField>

        <FormField id="cadastro-sexo" label="Sexo biológico">
          <Select
            value={form.sexo}
            disabled={busy}
            onValueChange={(value) => {
              const sexo = value as SexoBiologico;
              onChangeForm({
                ...form,
                sexo,
                gestante: sexo === "F" ? form.gestante : false,
                amamentando: sexo === "F" ? form.amamentando : false,
              });
            }}
          >
            <SelectTrigger id="cadastro-sexo">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="F">Feminino</SelectItem>
              <SelectItem value="M">Masculino</SelectItem>
            </SelectContent>
          </Select>
        </FormField>
      </div>

      {form.sexo === "F" && (
        <div className="flex flex-wrap gap-x-6 gap-y-3">
          <Label
            htmlFor="cadastro-gestante"
            className="flex min-h-11 cursor-pointer items-center gap-2.5"
          >
            <Checkbox
              id="cadastro-gestante"
              checked={form.gestante}
              disabled={busy}
              onCheckedChange={(checked) => onChangeForm({ ...form, gestante: checked === true })}
            />
            Estou gestante
          </Label>
          <Label
            htmlFor="cadastro-amamentando"
            className="flex min-h-11 cursor-pointer items-center gap-2.5"
          >
            <Checkbox
              id="cadastro-amamentando"
              checked={form.amamentando}
              disabled={busy}
              onCheckedChange={(checked) =>
                onChangeForm({ ...form, amamentando: checked === true })
              }
            />
            Estou amamentando
          </Label>
        </div>
      )}
    </FormSection>
  );
}
