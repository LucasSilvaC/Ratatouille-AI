"use client";

import { Alert } from "@/components/atoms/alert";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/atoms/tabs";
import { ErrorState, PageHeader } from "@/components/molecules/planner-feedback";
import { CadastroFormSection } from "@/features/planning/components/organisms/cadastro-form-section";
import { SubstituteDialog } from "@/features/planning/components/organisms/substitute-dialog";
import { WeeklyPlannerView } from "@/features/planning/components/organisms/weekly-planner-view";
import {
  usePlanningWorkspace,
  type InitialWorkspaceInput,
} from "@/features/planning/view-models/use-planning-workspace";

export function PlanningWorkspace({ initialData }: { initialData: InitialWorkspaceInput }) {
  const vm = usePlanningWorkspace(initialData);

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <PageHeader
        eyebrow="GUARDIÃO + PLANEJADOR"
        title="Cadastro alimentar e cardápio semanal"
        description="Preencha seus dados corporais, atividade física (PAL) e restrições para gerar e salvar seus planejamentos diários pela API."
      />

      {vm.error && <ErrorState message={vm.error} onRetry={() => void vm.refreshWeek()} />}
      {vm.notice && <Alert className="border-herb/30 bg-herb-soft text-herb">{vm.notice}</Alert>}

      <Tabs
        value={vm.activeTab}
        onValueChange={(value) => vm.setActiveTab(value as "cadastro" | "semana")}
      >
        <TabsList aria-label="Seções do planejador">
          <TabsTrigger value="cadastro">Cadastro e triagem</TabsTrigger>
          <TabsTrigger value="semana">Cardápio semanal</TabsTrigger>
        </TabsList>

        <TabsContent value="cadastro">
          <CadastroFormSection
            form={vm.form}
            naoMisturar={vm.naoMisturar}
            metodo={vm.metodo}
            preview={vm.guardianPreview}
            savedMetas={vm.profile?.metas ?? null}
            busyAction={vm.busyAction}
            onChangeForm={vm.setForm}
            onChangeNaoMisturar={vm.setNaoMisturar}
            onChangeMetodo={vm.setMetodo}
            onSaveProfile={() => void vm.saveProfile()}
            onSaveAndGenerate={() => void vm.saveProfileAndGenerateWeek()}
          />
        </TabsContent>

        <TabsContent value="semana">
          <WeeklyPlannerView
            profile={vm.profile}
            weekStart={vm.weekStart}
            selectedDate={vm.selectedDate}
            daysByDate={vm.daysByDate}
            politica={vm.politica}
            busyAction={vm.busyAction}
            onSelectDate={vm.setSelectedDate}
            onChangePolitica={vm.setPolitica}
            onPrevWeek={() => void vm.prevWeek()}
            onNextWeek={() => void vm.nextWeek()}
            onCurrentWeek={() => void vm.goToCurrentWeek()}
            onGenerateWeek={() => void vm.generateWeek()}
            onGenerateDay={(dateIso) => void vm.generateSingleDay(dateIso)}
            onDeleteDay={(dateIso) => void vm.deleteDay(dateIso)}
            onChooseOption={(dateIso, refeicao, pos) =>
              void vm.chooseOption(dateIso, refeicao, pos)
            }
            onOpenSubstitutes={(dateIso, refeicao, pos, grupo, label) =>
              void vm.openSubstitutes(dateIso, refeicao, pos, grupo, label)
            }
            onGoToCadastro={() => vm.setActiveTab("cadastro")}
          />
        </TabsContent>
      </Tabs>

      <SubstituteDialog
        state={vm.substituteDialog}
        onClose={vm.closeSubstitutes}
        onConfirmSwap={(codigo) => void vm.confirmSwap(codigo)}
      />
    </div>
  );
}
