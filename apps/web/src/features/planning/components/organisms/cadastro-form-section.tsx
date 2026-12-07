"use client";

import { Button } from "@/components/atoms/button";
import { Card } from "@/components/atoms/card";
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
import { GuardianSummaryCard } from "@/features/planning/components/molecules/guardian-summary-card";
import { PalSlider } from "@/features/planning/components/molecules/pal-slider";
import { TagGroup } from "@/features/planning/components/molecules/tag-group";
import {
  ALERGIAS,
  CONDICOES,
  ESTILOS,
  INTOLERANCIAS,
  METODOS_ENERGIA,
  NAO_MISTURAR_PARES,
  PRONOMES,
  REFEICOES_CADASTRO,
  REGIOES,
} from "@/features/planning/model/catalog";
import type {
  AvaliacaoGuardiao,
  CadastroForm,
  EntradaPlanejador,
  MetodoEnergia,
  MetasPerfil,
  RegiaoBrasil,
  SexoBiologico,
  TipoNaoMisturar,
} from "@/features/planning/model/planning.types";

interface CadastroFormSectionProps {
  form: CadastroForm;
  naoMisturar: [TipoNaoMisturar, TipoNaoMisturar][];
  metodo: MetodoEnergia;
  preview: AvaliacaoGuardiao & { entrada: EntradaPlanejador | null };
  savedMetas: MetasPerfil | null;
  busyAction: string | null;
  onChangeForm: (next: CadastroForm) => void;
  onChangeNaoMisturar: (next: [TipoNaoMisturar, TipoNaoMisturar][]) => void;
  onChangeMetodo: (next: MetodoEnergia) => void;
  onSaveProfile: () => void;
  onSaveAndGenerate: () => void;
}

function pairId(par: readonly [TipoNaoMisturar, TipoNaoMisturar]): string {
  return [...par].sort().join("-");
}

export function CadastroFormSection({
  form,
  naoMisturar,
  metodo,
  preview,
  savedMetas,
  busyAction,
  onChangeForm,
  onChangeNaoMisturar,
  onChangeMetodo,
  onSaveProfile,
  onSaveAndGenerate,
}: CadastroFormSectionProps) {
  const busy = busyAction !== null;
  const blocked = preview.status === "BLOQUEIA";
  const selectedNaoMisturarIds = naoMisturar.map(pairId);

  function handleNaoMisturarChange(ids: string[]) {
    const mapped = NAO_MISTURAR_PARES.filter((item) => ids.includes(item.id)).map(
      (item) => item.par,
    );
    onChangeNaoMisturar(mapped);
  }

  return (
    <div className="grid grid-cols-1 items-start gap-6 lg:grid-cols-[minmax(0,1fr)_360px]">
      <form
        className="space-y-5"
        onSubmit={(event) => {
          event.preventDefault();
          onSaveAndGenerate();
        }}
      >
        <Card className="space-y-4 p-5">
          <h2 className="text-lg font-semibold">Identificação</h2>
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-2">
              <Label htmlFor="cadastro-nome">Nome</Label>
              <Input
                id="cadastro-nome"
                maxLength={60}
                value={form.nome}
                disabled={busy}
                placeholder="Como prefere ser chamado(a)?"
                onChange={(event) => onChangeForm({ ...form, nome: event.target.value })}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="cadastro-pronome">Pronome</Label>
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
            </div>

            <div className="space-y-2">
              <Label htmlFor="cadastro-nascimento">Data de nascimento</Label>
              <Input
                id="cadastro-nascimento"
                type="date"
                required
                value={form.data_nascimento}
                disabled={busy}
                onChange={(event) => onChangeForm({ ...form, data_nascimento: event.target.value })}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="cadastro-regiao">Região</Label>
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
            </div>
          </div>
        </Card>

        <Card className="space-y-4 p-5">
          <h2 className="text-lg font-semibold">Dados corporais</h2>
          <div className="grid gap-4 sm:grid-cols-3">
            <div className="space-y-2">
              <Label htmlFor="cadastro-altura">Altura (m)</Label>
              <Input
                id="cadastro-altura"
                type="number"
                step="0.01"
                min={1}
                max={2.5}
                required
                disabled={busy}
                value={Number.isFinite(form.altura) ? form.altura : ""}
                onChange={(event) =>
                  onChangeForm({ ...form, altura: Number.parseFloat(event.target.value) || 0 })
                }
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="cadastro-peso">Peso (kg)</Label>
              <Input
                id="cadastro-peso"
                type="number"
                step="0.1"
                min={30}
                max={300}
                required
                disabled={busy}
                value={Number.isFinite(form.peso) ? form.peso : ""}
                onChange={(event) =>
                  onChangeForm({ ...form, peso: Number.parseFloat(event.target.value) || 0 })
                }
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="cadastro-sexo">Sexo biológico</Label>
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
            </div>
          </div>

          {form.sexo === "F" && (
            <div className="flex flex-wrap gap-4 border-t pt-3">
              <Label htmlFor="cadastro-gestante" className="flex cursor-pointer items-center gap-2">
                <Checkbox
                  id="cadastro-gestante"
                  checked={form.gestante}
                  disabled={busy}
                  onCheckedChange={(checked) =>
                    onChangeForm({ ...form, gestante: checked === true })
                  }
                />
                Estou gestante
              </Label>
              <Label
                htmlFor="cadastro-amamentando"
                className="flex cursor-pointer items-center gap-2"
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
        </Card>

        <Card className="space-y-4 p-5">
          <PalSlider
            value={form.pal}
            disabled={busy}
            onChange={(pal) => onChangeForm({ ...form, pal })}
          />
          <div className="space-y-2 border-t pt-3">
            <Label htmlFor="cadastro-metodo">Método de cálculo energético</Label>
            <Select
              value={metodo}
              disabled={busy}
              onValueChange={(value) => onChangeMetodo(value as MetodoEnergia)}
            >
              <SelectTrigger id="cadastro-metodo">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {METODOS_ENERGIA.map((item) => (
                  <SelectItem key={item.id} value={item.id}>
                    {item.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </Card>

        <TagGroup
          title="Estilo alimentar"
          options={ESTILOS}
          selected={[form.estilo_alimentar]}
          mode="single"
          idPrefix="estilo"
          onChange={([next]) => {
            if (next) onChangeForm({ ...form, estilo_alimentar: next });
          }}
        />

        <div className="space-y-3 rounded-2xl border p-4">
          <TagGroup
            title="Alergias"
            options={ALERGIAS}
            selected={form.alergias}
            mode="multi"
            idPrefix="alergia"
            onChange={(alergias) => onChangeForm({ ...form, alergias })}
          />
          <div className="space-y-1.5 px-1">
            <Label htmlFor="cadastro-alergia-outra">Outra alergia (texto livre)</Label>
            <Input
              id="cadastro-alergia-outra"
              maxLength={120}
              disabled={busy}
              placeholder="ex.: camarão, kiwi"
              value={form.alergia_outra}
              onChange={(event) => onChangeForm({ ...form, alergia_outra: event.target.value })}
            />
          </div>
        </div>

        <div className="space-y-3 rounded-2xl border p-4">
          <TagGroup
            title="Intolerâncias"
            options={INTOLERANCIAS}
            selected={form.intolerancias}
            mode="multi"
            idPrefix="intolerancia"
            onChange={(intolerancias) => onChangeForm({ ...form, intolerancias })}
          />
          <div className="space-y-1.5 px-1">
            <Label htmlFor="cadastro-intolerancia-outra">Outra intolerância (texto livre)</Label>
            <Input
              id="cadastro-intolerancia-outra"
              maxLength={120}
              disabled={busy}
              value={form.intolerancia_outra}
              onChange={(event) =>
                onChangeForm({ ...form, intolerancia_outra: event.target.value })
              }
            />
          </div>
        </div>

        <TagGroup
          title="Condições de saúde"
          description="Marque somente diagnósticos confirmados por profissional."
          options={CONDICOES.map((c) => ({
            id: c.id,
            label: c.label,
            badge:
              c.status === "NAO" ? "Não atende" : c.status === "PARCIAL" ? "Parcial" : undefined,
          }))}
          selected={form.condicoes_saude}
          mode="multi"
          idPrefix="condicao"
          onChange={(condicoes_saude) => onChangeForm({ ...form, condicoes_saude })}
        />

        <TagGroup
          title="Refeições do dia"
          description="O Planejador organiza suas metas entre café da manhã, almoço, lanche e jantar."
          options={REFEICOES_CADASTRO}
          selected={form.refeicoes}
          mode="multi"
          idPrefix="refeicao"
          onChange={(refeicoes) => onChangeForm({ ...form, refeicoes })}
        />

        <TagGroup
          title="Combinações a evitar no mesmo prato (não misturar)"
          options={NAO_MISTURAR_PARES.map((item) => ({ id: item.id, label: item.label }))}
          selected={selectedNaoMisturarIds}
          mode="multi"
          idPrefix="nao-misturar"
          onChange={handleNaoMisturarChange}
        />

        <Card className="space-y-2 p-5">
          <Label htmlFor="cadastro-nao-gosta">O que você não gosta? (separe por vírgula)</Label>
          <textarea
            id="cadastro-nao-gosta"
            maxLength={300}
            disabled={busy}
            placeholder="jiló, fígado, quiabo"
            value={form.nao_gosta}
            onChange={(event) => onChangeForm({ ...form, nao_gosta: event.target.value })}
            className="border-input bg-card focus-visible:ring-ring min-h-20 w-full rounded-xl border px-3 py-2 text-sm outline-none focus-visible:ring-2"
          />
        </Card>

        <div className="flex flex-wrap gap-3">
          <Button
            type="button"
            variant="outline"
            loading={busyAction === "save-profile"}
            disabled={busy}
            onClick={onSaveProfile}
          >
            Salvar perfil
          </Button>
          <Button
            type="submit"
            variant="mouse"
            loading={busyAction === "generate-week"}
            loadingLabel="Gerando cardápio da semana…"
            disabled={busy || blocked}
          >
            Salvar e gerar semana (7 dias)
          </Button>
        </div>
      </form>

      <GuardianSummaryCard preview={preview} savedMetas={savedMetas} />
    </div>
  );
}
