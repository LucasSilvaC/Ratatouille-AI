"use client";

import { UserRound } from "lucide-react";

import { Input } from "@/components/atoms/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/atoms/select";
import { FormField } from "@/features/planning/components/molecules/form-field";
import { FormSection } from "@/features/planning/components/molecules/form-section";
import { PRONOMES, REGIOES } from "@/features/planning/model/catalog";
import type { CadastroForm, RegiaoBrasil } from "@/features/planning/model/planning.types";

interface CadastroAboutSectionProps {
  form: CadastroForm;
  busy: boolean;
  onChangeForm: (next: CadastroForm) => void;
}

export function CadastroAboutSection({ form, busy, onChangeForm }: CadastroAboutSectionProps) {
  return (
    <FormSection
      id="cadastro-sobre"
      icon={UserRound}
      title="Sobre você"
      description="Idade e região ajustam as metas e os alimentos típicos do seu cardápio."
    >
      <div className="grid gap-4 sm:grid-cols-2">
        <FormField id="cadastro-nome" label="Nome">
          <Input
            id="cadastro-nome"
            maxLength={60}
            autoComplete="given-name"
            value={form.nome}
            disabled={busy}
            placeholder="Como prefere ser chamado(a)?"
            onChange={(event) => onChangeForm({ ...form, nome: event.target.value })}
          />
        </FormField>

        <FormField id="cadastro-pronome" label="Pronome">
          <Select
            value={form.pronome || "_none"}
            disabled={busy}
            onValueChange={(value) =>
              onChangeForm({ ...form, pronome: value === "_none" ? "" : value })
            }
          >
            <SelectTrigger id="cadastro-pronome">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {PRONOMES.map((pronome) => (
                <SelectItem key={pronome.id || "_none"} value={pronome.id || "_none"}>
                  {pronome.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </FormField>

        <FormField id="cadastro-nascimento" label="Data de nascimento">
          <Input
            id="cadastro-nascimento"
            type="date"
            required
            autoComplete="bday"
            value={form.data_nascimento}
            disabled={busy}
            onChange={(event) => onChangeForm({ ...form, data_nascimento: event.target.value })}
          />
        </FormField>

        <FormField id="cadastro-regiao" label="Região">
          <Select
            value={form.regiao}
            disabled={busy}
            onValueChange={(value) => onChangeForm({ ...form, regiao: value as RegiaoBrasil })}
          >
            <SelectTrigger id="cadastro-regiao">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {REGIOES.map((regiao) => (
                <SelectItem key={regiao} value={regiao}>
                  {regiao}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </FormField>
      </div>
    </FormSection>
  );
}
