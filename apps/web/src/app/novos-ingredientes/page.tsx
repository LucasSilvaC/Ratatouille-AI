import type { Metadata } from "next";

import { PageHeader } from "@/components/molecules/planner-feedback";
import { AppHeader } from "@/components/organisms/app-header";
import { ProductSearchForm } from "@/features/products/components/organisms/product-search-form";

export const metadata: Metadata = { title: "Novos ingredientes" };

export default function NewIngredientsPage() {
  return (
    <>
      <AppHeader />
      <main className="app-main">
        <PageHeader
          title="Novos ingredientes"
          description="Busque produtos no Open Food Facts e consulte seu grau de processamento, ingredientes e informações nutricionais."
        />
        <ProductSearchForm />
      </main>
    </>
  );
}
