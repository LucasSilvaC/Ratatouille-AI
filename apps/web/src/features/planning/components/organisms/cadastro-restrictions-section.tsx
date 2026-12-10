"use client";

import { ShieldAlert } from "lucide-react";

import { Alert } from "@/components/atoms/alert";
import { Input } from "@/components/atoms/input";
import { FormField } from "@/features/planning/components/molecules/form-field";
import { FormSection } from "@/features/planning/components/molecules/form-section";
import { TagGroup } from "@/features/planning/components/molecules/tag-group";
import {
  ALERGIAS,
  CONDICOES,
  DISCLAIMER_ALERGIA,
  INTOLERANCIAS,
  NAO_MISTURAR_PARES,
} from "@/features/planning/model/catalog";
import type { CadastroForm, TipoNaoMisturar } from "@/features/planning/model/planning.types";

interface CadastroRestrictionsSectionProps {
  form: CadastroForm;
  naoMisturar: [TipoNaoMisturar, TipoNaoMisturar][];
  busy: boolean;
  onChangeForm: (next: CadastroForm) => void;
  onChangeNaoMisturar: (next: [TipoNaoMisturar, TipoNaoMisturar][]) => void;
}

const CONDICAO_OPTIONS = CONDICOES.map((c) => ({
  id: c.id,
  label: c.label,
  badge: c.status === "NAO" ? "Não atende" : c.status === "PARCIAL" ? "Parcial" : undefined,
}));

const NAO_MISTURAR_OPTIONS = NAO_MISTURAR_PARES.map((item) => ({ id: item.id, label: item.label }));

function pairId(par: readonly [TipoNaoMisturar, TipoNaoMisturar]): string {
  return [...par].sort().join("-");
}

export function CadastroRestrictionsSection({
  form,
  naoMisturar,
  busy,
  onChangeForm,
  onChangeNaoMisturar,
}: CadastroRestrictionsSectionProps) {
  function handleNaoMisturarChange(ids: string[]) {
    onChangeNaoMisturar(
      NAO_MISTURAR_PARES.filter((item) => ids.includes(item.id)).map((item) => item.par),
    );
  }

  return (
    <FormSection
      id="cadastro-restricoes"
      icon={ShieldAlert}
      title="Restrições"
      description="O que nunca pode aparecer no seu prato. O Guardião bloqueia esses itens em todas as sugestões."
    >
      <TagGroup
        title="Alergias"
        options={ALERGIAS}
        selected={form.alergias}
        mode="multi"
        idPrefix="alergia"
        disabled={busy}
        onChange={(alergias) => onChangeForm({ ...form, alergias })}
      >
        <FormField
          id="cadastro-alergia-outra"
          label="Outra alergia (texto livre)"
          className="sm:max-w-md"
        >
          <Input
            id="cadastro-alergia-outra"
            maxLength={120}
            placeholder="ex.: camarão, kiwi"
            value={form.alergia_outra}
            onChange={(event) => onChangeForm({ ...form, alergia_outra: event.target.value })}
          />
        </FormField>
        <Alert>{DISCLAIMER_ALERGIA}</Alert>
      </TagGroup>

      <TagGroup
        title="Intolerâncias"
        options={INTOLERANCIAS}
        selected={form.intolerancias}
        mode="multi"
        idPrefix="intolerancia"
        disabled={busy}
        onChange={(intolerancias) => onChangeForm({ ...form, intolerancias })}
      >
        <FormField
          id="cadastro-intolerancia-outra"
          label="Outra intolerância (texto livre)"
          className="sm:max-w-md"
        >
          <Input
            id="cadastro-intolerancia-outra"
            maxLength={120}
            value={form.intolerancia_outra}
            onChange={(event) => onChangeForm({ ...form, intolerancia_outra: event.target.value })}
          />
        </FormField>
      </TagGroup>

      <TagGroup
        title="Condições de saúde"
        description="Marque somente diagnósticos confirmados por profissional."
        options={CONDICAO_OPTIONS}
        selected={form.condicoes_saude}
        mode="multi"
        idPrefix="condicao"
        disabled={busy}
        onChange={(condicoes_saude) => onChangeForm({ ...form, condicoes_saude })}
      />

      <TagGroup
        title="Combinações a evitar no mesmo prato (não misturar)"
        options={NAO_MISTURAR_OPTIONS}
        selected={naoMisturar.map(pairId)}
        mode="multi"
        idPrefix="nao-misturar"
        disabled={busy}
        onChange={handleNaoMisturarChange}
      />
    </FormSection>
  );
}
