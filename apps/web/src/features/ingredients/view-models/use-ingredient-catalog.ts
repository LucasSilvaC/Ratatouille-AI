"use client";

import { useMemo, useState, useTransition } from "react";

import {
  createIngredient,
  deleteIngredient,
  loadIngredientCatalog,
  updateIngredient,
} from "@/features/ingredients/actions/ingredient.action";
import type {
  Ingredient,
  IngredientCatalog,
  IngredientFilters,
  IngredientResult,
} from "@/features/ingredients/model/ingredient.types";

export type CatalogLayout = "table" | "cards";

export type IngredientDialog =
  { mode: "create" } | { mode: "edit" | "delete"; ingredient: Ingredient };

const defaultFilters: IngredientFilters = { search: "", codigo: "", classe: "", page: 1 };
const emptyClasses: IngredientCatalog["classes"] = [];
const mutationMessages = {
  create: "Ingrediente cadastrado.",
  edit: "Ingrediente atualizado.",
  delete: "Ingrediente excluído.",
};

function submitIngredient(dialog: IngredientDialog, form: FormData) {
  if (dialog.mode === "delete") return deleteIngredient(dialog.ingredient.codigo);

  const ingredient: Ingredient = {
    codigo: dialog.mode === "edit" ? dialog.ingredient.codigo : String(form.get("codigo") ?? ""),
    descricao: String(form.get("descricao") ?? ""),
    classe: Number(form.get("classe")),
  };

  return dialog.mode === "edit" ? updateIngredient(ingredient) : createIngredient(ingredient);
}

export function useIngredientCatalog(initialCatalog: IngredientResult<IngredientCatalog>) {
  const [catalog, setCatalog] = useState(initialCatalog.ok ? initialCatalog.data : null);
  const [filters, setFilters] = useState(defaultFilters);
  const [draft, setDraft] = useState(defaultFilters);
  const [failedFilters, setFailedFilters] = useState(defaultFilters);
  const [error, setError] = useState(initialCatalog.ok ? "" : initialCatalog.message);
  const [notice, setNotice] = useState("");
  const [layout, setLayout] = useState<CatalogLayout>("table");
  const [expanded, setExpanded] = useState<string>();
  const [dialog, setDialog] = useState<IngredientDialog>();
  const [dialogError, setDialogError] = useState("");
  const [loading, startLoading] = useTransition();
  const [saving, startSaving] = useTransition();

  const classes = catalog?.classes ?? emptyClasses;
  const classNames = useMemo(() => new Map(classes.map(({ id, nome }) => [id, nome])), [classes]);

  async function refresh(next: IngredientFilters) {
    setError("");
    setFailedFilters(next);
    try {
      const result = await loadIngredientCatalog(next);
      if (!result.ok) {
        setError(result.message);
        return;
      }
      setCatalog(result.data);
      setFilters(next);
    } catch {
      setError("Não foi possível carregar os ingredientes. Tente novamente.");
    }
  }

  function load(next: IngredientFilters) {
    if (loading || saving) return;
    setExpanded(undefined);
    setNotice("");
    startLoading(() => refresh(next));
  }

  function applyFilters() {
    load({ ...draft, page: 1 });
  }

  function clearFilters() {
    setDraft(defaultFilters);
    load(defaultFilters);
  }

  function openDialog(next: IngredientDialog) {
    setDialogError("");
    setDialog(next);
  }

  function closeDialog() {
    if (!saving) setDialog(undefined);
  }

  function save(form: FormData) {
    if (!dialog || saving) return;
    setDialogError("");
    startSaving(async () => {
      try {
        const result = await submitIngredient(dialog, form);

        if (!result.ok) {
          setDialogError(result.message);
          return;
        }

        setDialog(undefined);
        setNotice(mutationMessages[dialog.mode]);
        const shouldGoBack =
          dialog.mode === "delete" && catalog?.page.items.length === 1 && filters.page > 1;
        if (dialog.mode === "delete") setExpanded(undefined);
        await refresh(shouldGoBack ? { ...filters, page: filters.page - 1 } : filters);
      } catch {
        setDialogError("Não foi possível salvar a alteração. Tente novamente.");
      }
    });
  }

  return {
    catalog,
    classNames,
    classes,
    filters,
    draft,
    setDraft,
    error,
    notice,
    loading,
    saving,
    layout,
    setLayout,
    expanded,
    toggleExpanded: (code: string) =>
      setExpanded((current) => (current === code ? undefined : code)),
    dialog,
    dialogError,
    openDialog,
    closeDialog,
    save,
    applyFilters,
    clearFilters,
    retry: () => load(failedFilters),
    goToPage: (page: number) => load({ ...filters, page }),
  };
}
