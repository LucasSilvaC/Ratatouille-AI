"use server";

import { z } from "zod";

import type {
  Ingredient,
  IngredientCatalog,
  IngredientFilters,
  IngredientResult,
} from "@/features/ingredients/model/ingredient.types";
import {
  FoodCatalogHttpError,
  readFoodCatalog,
  writeFood,
} from "@/server/ingredient-catalog-composition";
import { readSession } from "@/server/presentation/auth/session-cookies";

const filtersSchema = z.object({
  search: z.string().trim().max(150),
  codigo: z.string().refine((value) => Array.from(value).length <= 6),
  classe: z.string().regex(/^(?:[1-9]\d{0,9})?$/),
  page: z.number().int().positive(),
});

const codeSchema = z.string().refine((code) => Array.from(code).length === 6);
const ingredientSchema = z.object({
  codigo: codeSchema,
  descricao: z.string().trim().min(1),
  classe: z.number().int().positive().max(2_147_483_647),
});

function catalogError(error: unknown): IngredientResult<never> {
  if (error instanceof FoodCatalogHttpError && error.status === 401) {
    return { ok: false, message: "Sua sessão expirou. Entre novamente." };
  }
  return { ok: false, message: "Não foi possível consultar o catálogo. Tente novamente." };
}

async function mutateIngredient(
  method: "POST" | "PATCH" | "DELETE",
  codigo: string,
  fields?: Omit<Ingredient, "codigo">,
): Promise<IngredientResult<void>> {
  const { access, refresh } = await readSession();
  if (!access || !refresh) return { ok: false, message: "Sua sessão expirou. Entre novamente." };

  try {
    await writeFood(access, method, codigo, fields);
    return { ok: true, data: undefined };
  } catch (error) {
    if (error instanceof FoodCatalogHttpError) {
      switch (error.status) {
        case 400:
          return {
            ok: false,
            message:
              method === "POST"
                ? "Confira os dados e verifique se o código já está em uso."
                : "Confira os dados e a classe selecionada.",
          };
        case 401:
          return { ok: false, message: "Sua sessão expirou. Entre novamente." };
        case 403:
          return { ok: false, message: "Somente a equipe pode alterar o catálogo." };
        case 404:
          return { ok: false, message: "Este ingrediente não está mais no catálogo." };
        case 409:
          return {
            ok: false,
            message: "Este ingrediente possui vínculos e não pode ser excluído.",
          };
      }
    }
    return { ok: false, message: "Não foi possível concluir a operação. Tente novamente." };
  }
}

async function saveIngredient(method: "POST" | "PATCH", ingredient: Ingredient) {
  const parsed = ingredientSchema.safeParse(ingredient);
  if (!parsed.success) {
    return {
      ok: false,
      message: "Informe um código de seis caracteres, uma descrição e uma classe.",
    } as const;
  }
  const { codigo, ...fields } = parsed.data;
  return mutateIngredient(method, codigo, fields);
}

export async function createIngredient(ingredient: Ingredient): Promise<IngredientResult<void>> {
  return saveIngredient("POST", ingredient);
}

export async function updateIngredient(ingredient: Ingredient): Promise<IngredientResult<void>> {
  return saveIngredient("PATCH", ingredient);
}

export async function deleteIngredient(codigo: string): Promise<IngredientResult<void>> {
  const parsed = codeSchema.safeParse(codigo);
  if (!parsed.success) return { ok: false, message: "O código precisa ter seis caracteres." };
  return mutateIngredient("DELETE", parsed.data);
}

export async function loadIngredientCatalog(
  filters: IngredientFilters,
): Promise<IngredientResult<IngredientCatalog>> {
  const parsed = filtersSchema.safeParse(filters);
  if (!parsed.success) return { ok: false, message: "Confira os filtros informados." };
  const { access, refresh } = await readSession();
  if (!access || !refresh) return { ok: false, message: "Sua sessão expirou. Entre novamente." };

  const { page, ...fields } = parsed.data;
  const query = new URLSearchParams({ page: String(page) });
  for (const [key, value] of Object.entries(fields)) {
    if (value) query.set(key, value);
  }
  try {
    return { ok: true, data: await readFoodCatalog(access, query) };
  } catch (error) {
    return catalogError(error);
  }
}
