import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, expect, it, vi } from "vitest";

import { searchProductsAction } from "@/features/products/actions/search-products.action";
import { ProductSearchForm } from "@/features/products/components/organisms/product-search-form";

vi.mock("@/features/products/actions/get-product-details.action", () => ({}));
vi.mock("@/features/products/actions/search-products.action", () => ({
  searchProductsAction: vi.fn(),
}));

afterEach(() => {
  cleanup();
  vi.resetAllMocks();
});

it("paginates the submitted search instead of the current draft", async () => {
  const search = vi.mocked(searchProductsAction);
  search.mockResolvedValueOnce({
    status: "success",
    query: "aveia",
    filters: { nova: "with", nutrition: "without" },
    page: 1,
    pageCount: 2,
    products: [],
  });
  search.mockResolvedValueOnce({ status: "error" });

  const user = userEvent.setup();
  render(<ProductSearchForm />);

  const query = screen.getByRole("searchbox", { name: "Nome ou marca" });
  await user.type(query, "aveia");
  await user.click(screen.getByRole("button", { name: "Buscar" }));
  const next = await screen.findByRole("button", { name: /xima/ });

  await user.clear(query);
  await user.type(query, "cacau");
  await user.click(next);

  const submittedPage = search.mock.calls[1]?.[1];
  expect(submittedPage && Object.fromEntries(submittedPage)).toEqual({
    query: "aveia",
    nova: "with",
    nutrition: "without",
    page: "2",
  });
});
