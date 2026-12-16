import { afterEach, expect, it, vi } from "vitest";

import { searchProductsAction } from "@/features/products/actions/search-products.action";

vi.mock("@/server/presentation/auth/require-session", () => ({
  requireSession: vi.fn().mockResolvedValue(undefined),
}));

afterEach(() => vi.unstubAllGlobals());

it("treats a partial response from an upstream timeout as unavailable", async () => {
  vi.stubGlobal("fetch", async () => Response.json({ timed_out: true, hits: [] }));
  const form = new FormData();
  form.set("query", "aveia");

  await expect(searchProductsAction({ status: "idle" }, form)).resolves.toEqual({
    status: "error",
  });
});

it("loads the requested page with product details and available thumbnails", async () => {
  vi.stubGlobal("fetch", async (url: URL) => {
    expect(url.origin + url.pathname).toBe("https://search.openfoodfacts.org/search");
    expect(url.searchParams.get("q")).toBe("aveia");
    expect(url.searchParams.get("page")).toBe("2");
    expect(url.searchParams.get("fields")).toContain("image_front_small_url");
    expect(url.searchParams.get("fields")?.split(",")).toContain("nova_group");
    expect(url.searchParams.get("fields")?.split(",")).toContain("nutriments");
    return Response.json({
      page: 2,
      page_count: 3,
      hits: [
        {
          code: "01234567",
          product_name: "Oats",
          product_name_pt: "Aveia",
          brands: ["xx:Marca"],
          quantity: "400 g",
          nova_group: 1,
          nutriments: { fat_100g: 0 },
          image_front_small_url:
            "https://images.openfoodfacts.org/images/products/01234567/front_pt.2.200.jpg",
        },
        {
          code: "02345678",
          product_name: "Aveia em flocos",
          nova_group: 5,
          nutriments: { fat_100g: "0", fiber_100g: -1 },
          image_front_small_url: "https://untrusted.example/photo.jpg",
        },
      ],
    });
  });
  const form = new FormData();
  form.set("query", " aveia ");
  form.set("page", "2");

  await expect(searchProductsAction({ status: "idle" }, form)).resolves.toEqual({
    status: "success",
    query: "aveia",
    filters: { nova: "all", nutrition: "all" },
    page: 2,
    pageCount: 3,
    products: [
      {
        code: "01234567",
        name: "Aveia",
        brands: "Marca",
        quantity: "400 g",
        novaGroup: 1,
        hasNutrition: true,
        imageUrl: "https://images.openfoodfacts.org/images/products/01234567/front_pt.2.200.jpg",
      },
      {
        code: "02345678",
        name: "Aveia em flocos",
        brands: "",
        quantity: "",
        imageUrl: null,
        novaGroup: null,
        hasNutrition: false,
      },
    ],
  });
});

it("applies both availability filters upstream while preserving pagination", async () => {
  const fetchProducts = vi.fn(async (url: URL) => {
    expect(url.searchParams.get("page")).toBe("3");
    expect(url.searchParams.get("q")).toContain(
      "(aveia) AND NOT nova_group:(1 OR 2 OR 3 OR 4) AND (",
    );
    expect(url.searchParams.get("q")).toContain("nutriments.salt_100g:[0 TO *]");
    return Response.json({ page: 3, page_count: 7, hits: [] });
  });
  vi.stubGlobal("fetch", fetchProducts);
  const form = new FormData();
  form.set("query", "aveia");
  form.set("page", "3");
  form.set("nova", "without");
  form.set("nutrition", "with");

  await expect(searchProductsAction({ status: "idle" }, form)).resolves.toMatchObject({
    status: "success",
    page: 3,
    pageCount: 7,
    filters: { nova: "without", nutrition: "with" },
  });
  expect(fetchProducts).toHaveBeenCalledOnce();
});
