export interface Ingredient {
  codigo: string;
  descricao: string;
  classe: number;
}

export interface IngredientClass {
  id: number;
  nome: string;
}

export interface IngredientFilters {
  search: string;
  codigo: string;
  classe: string;
  page: number;
}

export interface IngredientPage {
  items: Ingredient[];
  total: number;
  pageCount: number;
  hasNext: boolean;
  hasPrevious: boolean;
}

export interface IngredientCatalog {
  page: IngredientPage;
  classes: IngredientClass[];
  canWrite: boolean;
}

export type IngredientResult<T> = { ok: true; data: T } | { ok: false; message: string };
