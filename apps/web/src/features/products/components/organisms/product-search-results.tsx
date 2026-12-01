import { ChevronLeft, ChevronRight } from "lucide-react";

import { Button } from "@/components/atoms/button";
import { LoadingIndicator } from "@/components/molecules/loading-indicator";
import { EmptyState, ErrorState } from "@/components/molecules/planner-feedback";
import type { ProductSearchState } from "@/features/products/actions/search-products.action";
import { ProductCard } from "@/features/products/components/molecules/product-card";

type SearchResultsProps = {
  state: ProductSearchState;
  action: (formData: FormData) => void;
  isPending: boolean;
};

type PaginationProps = Omit<SearchResultsProps, "state"> & {
  result: Extract<ProductSearchState, { status: "success" }>;
};

function ProductSearchPagination({ result, action, isPending }: PaginationProps) {
  const { query, filters, page, pageCount } = result;

  return (
    <nav aria-label="Paginação dos produtos">
      <form action={action} className="flex flex-wrap items-center justify-center gap-3">
        <input type="hidden" name="query" value={query} />
        <input type="hidden" name="nova" value={filters.nova} />
        <input type="hidden" name="nutrition" value={filters.nutrition} />
        <Button
          type="submit"
          name="page"
          value={page - 1}
          variant="outline"
          className="cursor-pointer"
          disabled={isPending || page <= 1}
        >
          <ChevronLeft size={17} aria-hidden="true" /> Anterior
        </Button>
        <Button
          type="submit"
          name="page"
          value={page + 1}
          variant="outline"
          className="cursor-pointer"
          disabled={isPending || page >= pageCount}
        >
          Próxima <ChevronRight size={17} aria-hidden="true" />
        </Button>
        <p role="status" className="text-muted-foreground w-full text-center text-sm tabular-nums">
          Página {page} de {pageCount}
        </p>
      </form>
    </nav>
  );
}

export function ProductSearchResults({ state, action, isPending }: SearchResultsProps) {
  const result = state.status === "success" ? state : undefined;

  return (
    <section aria-label="Resultados da busca" aria-busy={isPending} className="space-y-4">
      {isPending && <LoadingIndicator message="Consultando o Open Food Facts…" compact />}
      {!isPending && state.status === "error" && (
        <ErrorState message="Não foi possível consultar o Open Food Facts. Tente buscar novamente em instantes." />
      )}
      {!isPending && result?.products.length === 0 && (
        <EmptyState
          title="Nenhum produto encontrado"
          description="Tente outro nome, marca ou combinação de filtros."
        />
      )}
      {result && result.products.length > 0 && (
        <>
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <h2 className="text-xl font-semibold">Resultados para “{result.query}”</h2>
            {result.pageCount === 1 && (
              <p role="status" className="text-muted-foreground text-sm tabular-nums">
                Página {result.page} de {result.pageCount}
              </p>
            )}
          </div>
          <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
            {result.products.map((product) => (
              <li key={product.code}>
                <ProductCard product={product} />
              </li>
            ))}
          </ul>
        </>
      )}
      {result && result.pageCount > 1 && (
        <ProductSearchPagination result={result} action={action} isPending={isPending} />
      )}
    </section>
  );
}
