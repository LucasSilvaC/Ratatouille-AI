import "server-only";

import { z } from "zod";

const food = z.object({
  codigo: z.string(),
  descricao: z.string(),
  classe: z.number().int(),
});
const foodClass = z.object({ id: z.number().int(), nome: z.string() });
const metadata = z.object({ actions: z.object({ POST: z.object({}).optional() }).optional() });

function pagination<T extends z.ZodType>(item: T) {
  return z.object({
    count: z.number().int().nonnegative(),
    next: z.string().nullable(),
    previous: z.string().nullable(),
    results: z.array(item),
  });
}

const foodPage = pagination(food);
const classPage = pagination(foodClass);
const catalogPageSize = 50; // CatalogPagination in Django.

export class FoodCatalogHttpError extends Error {
  constructor(readonly status: number) {
    super("A operação do catálogo falhou.");
  }
}

async function request(
  access: string,
  path: string,
  method: "GET" | "OPTIONS" | "POST" | "PATCH" | "DELETE",
  query?: URLSearchParams,
  body?: object,
) {
  const base = process.env.WEB_AUTH_API_URL || `http://localhost:${process.env.API_PORT || "8000"}`;
  const url = new URL(`/api/${path}`, base);
  if (query) url.search = query.toString();
  const response = await fetch(url, {
    method,
    headers: {
      Accept: "application/json",
      Authorization: `Bearer ${access}`,
      ...(body && { "Content-Type": "application/json" }),
    },
    body: body && JSON.stringify(body),
    cache: "no-store",
    redirect: "error",
    signal: AbortSignal.timeout(8000),
  });
  if (!response.ok) throw new FoodCatalogHttpError(response.status);
  return response;
}

async function listClasses(access: string) {
  const classes: z.infer<typeof foodClass>[] = [];
  for (let page = 1; ; page += 1) {
    const query = new URLSearchParams({ page: String(page) });
    const response = await request(access, "classes/", "GET", query);
    const result = classPage.parse(await response.json());
    classes.push(...result.results);
    if (!result.next) return classes;
  }
}

async function canWriteFoods(access: string) {
  const response = await request(access, "alimentos/", "OPTIONS");
  return metadata.parse(await response.json()).actions?.POST !== undefined;
}

export async function readFoodCatalog(access: string, query: URLSearchParams) {
  const [response, classes, canWrite] = await Promise.all([
    request(access, "alimentos/", "GET", query),
    listClasses(access),
    canWriteFoods(access),
  ]);
  const page = foodPage.parse(await response.json());
  return {
    classes: classes.sort((a, b) => a.nome.localeCompare(b.nome, "pt-BR")),
    canWrite,
    page: {
      items: page.results,
      total: page.count,
      pageCount: Math.ceil(page.count / catalogPageSize),
      hasNext: Boolean(page.next),
      hasPrevious: Boolean(page.previous),
    },
  };
}

export async function writeFood(
  access: string,
  method: "POST" | "PATCH" | "DELETE",
  codigo: string,
  fields?: Omit<z.infer<typeof food>, "codigo">,
) {
  const path = method === "POST" ? "alimentos/" : `alimentos/${encodeURIComponent(codigo)}/`;
  const body = method === "POST" ? { codigo, ...fields } : fields;
  await request(access, path, method, undefined, body);
}
