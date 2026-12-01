"use server";

import { z } from "zod";

import { requireSession } from "@/server/presentation/auth/require-session";
import {
  type OpenFoodFactsFilters,
  type OpenFoodFactsProduct,
  searchOpenFoodFacts,
} from "@/server/product-search-composition";

export type ProductSearchState =
  | { status: "idle" }
  | { status: "invalid" | "error" }
  | {
      status: "success";
      query: string;
      filters: OpenFoodFactsFilters;
      page: number;
      pageCount: number;
      products: OpenFoodFactsProduct[];
    };

const querySchema = z.string().trim().min(2).max(100);
const availabilitySchema = z.enum(["all", "with", "without"]);
const filtersSchema = z.object({ nova: availabilitySchema, nutrition: availabilitySchema });
const pageSchema = z
  .string()
  .regex(/^[1-9]\d*$/)
  .transform(Number)
  .pipe(z.number().int().positive());

export async function searchProductsAction(
  _: ProductSearchState,
  formData: FormData,
): Promise<ProductSearchState> {
  await requireSession();
  const query = querySchema.safeParse(formData.get("query"));
  const page = pageSchema.safeParse(formData.get("page") ?? "1");
  const filters = filtersSchema.safeParse({
    nova: formData.get("nova") ?? "all",
    nutrition: formData.get("nutrition") ?? "all",
  });
  if (!query.success || !page.success || !filters.success) return { status: "invalid" };

  try {
    return {
      status: "success",
      query: query.data,
      filters: filters.data,
      ...(await searchOpenFoodFacts(query.data, page.data, filters.data)),
    };
  } catch {
    return { status: "error" };
  }
}
