"use client";

import { ChevronLeft, ChevronRight, LayoutGrid, Plus, Table2 } from "lucide-react";

import { Button } from "@/components/atoms/button";
import { LoadingIndicator } from "@/components/molecules/loading-indicator";
import { EmptyState, ErrorState, PageHeader } from "@/components/molecules/planner-feedback";
import { IngredientEditor } from "@/features/ingredients/components/organisms/ingredient-editor";
import { IngredientFilters } from "@/features/ingredients/components/organisms/ingredient-filters";
import { IngredientResults } from "@/features/ingredients/components/organisms/ingredient-results";
import type {
  IngredientCatalog,
  IngredientResult,
} from "@/features/ingredients/model/ingredient.types";
import { useIngredientCatalog } from "@/features/ingredients/view-models/use-ingredient-catalog";

interface IngredientCatalogViewProps {
  initialCatalog: IngredientResult<IngredientCatalog>;
}

export function IngredientCatalogView({ initialCatalog }: IngredientCatalogViewProps) {
  const vm = useIngredientCatalog(initialCatalog);
  const page = vm.catalog?.page;
  const canWrite = vm.catalog?.canWrite ?? false;
  const busy = vm.loading || vm.saving;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-x-6 gap-y-2">
        <PageHeader
          title="Ingredientes"
          description="Consulte o catálogo de alimentos por descrição, código ou classe."
        />
        {canWrite && (
          <Button
            className="cursor-pointer"
            disabled={busy || vm.classes.length === 0}
            onClick={() => vm.openDialog({ mode: "create" })}
          >
            <Plus size={18} aria-hidden="true" />
            Novo ingrediente
          </Button>
        )}
      </div>
      {canWrite && vm.classes.length === 0 && (
        <p className="text-muted-foreground text-sm" role="status">
          Nenhuma classe está disponível para cadastrar um ingrediente.
        </p>
      )}
      <IngredientFilters
        draft={vm.draft}
        classes={vm.classes}
        busy={busy}
        onChange={vm.setDraft}
        onApply={vm.applyFilters}
        onClear={vm.clearFilters}
      />
      {vm.notice && (
        <p role="status" className="text-herb text-sm font-medium">
          {vm.notice}
        </p>
      )}
      {vm.error && <ErrorState message={vm.error} onRetry={busy ? undefined : vm.retry} />}
      {vm.loading && <LoadingIndicator message="Carregando ingredientes…" compact />}
      {page && (
        <section aria-label="Resultados do catálogo" aria-busy={busy} className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <p role="status" className="text-muted-foreground text-sm">
              {page.total === 1
                ? "1 ingrediente encontrado"
                : `${page.total} ingredientes encontrados`}
            </p>
            <div role="group" aria-label="Visualização do catálogo" className="flex gap-2">
              <Button
                size="sm"
                variant={vm.layout === "table" ? "default" : "outline"}
                className="cursor-pointer"
                aria-pressed={vm.layout === "table"}
                onClick={() => vm.setLayout("table")}
              >
                <Table2 size={17} aria-hidden="true" />
                Tabela
              </Button>
              <Button
                size="sm"
                variant={vm.layout === "cards" ? "default" : "outline"}
                className="cursor-pointer"
                aria-pressed={vm.layout === "cards"}
                onClick={() => vm.setLayout("cards")}
              >
                <LayoutGrid size={17} aria-hidden="true" />
                Cartões
              </Button>
            </div>
          </div>
          {page.items.length > 0 ? (
            <IngredientResults
              items={page.items}
              classNames={vm.classNames}
              layout={vm.layout}
              expanded={vm.expanded}
              canWrite={canWrite}
              busy={busy}
              onExpand={vm.toggleExpanded}
              onManage={vm.openDialog}
            />
          ) : (
            <EmptyState
              title="Nenhum ingrediente encontrado"
              description="Tente outro termo ou limpe os filtros para ampliar a busca."
            />
          )}
          {(page.hasPrevious || page.hasNext) && (
            <nav
              aria-label="Paginação do catálogo"
              className="flex flex-wrap items-center justify-center gap-3"
            >
              <Button
                size="sm"
                variant="outline"
                className="cursor-pointer"
                disabled={busy || !page.hasPrevious}
                onClick={() => vm.goToPage(vm.filters.page - 1)}
              >
                <ChevronLeft size={17} aria-hidden="true" />
                Anterior
              </Button>
              <Button
                size="sm"
                variant="outline"
                className="cursor-pointer"
                disabled={busy || !page.hasNext}
                onClick={() => vm.goToPage(vm.filters.page + 1)}
              >
                Próxima
                <ChevronRight size={17} aria-hidden="true" />
              </Button>
              <p
                role="status"
                className="text-muted-foreground w-full text-center text-sm tabular-nums"
              >
                Página {vm.filters.page} de {page.pageCount}
              </p>
            </nav>
          )}
        </section>
      )}
      <IngredientEditor
        dialog={vm.dialog}
        classes={vm.classes}
        saving={vm.saving}
        error={vm.dialogError}
        onClose={vm.closeDialog}
        onSubmit={vm.save}
      />
    </div>
  );
}
