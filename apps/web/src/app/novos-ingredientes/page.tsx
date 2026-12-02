import type { Metadata } from "next";

import { PageHeader } from "@/components/molecules/planner-feedback";
import { AppHeader } from "@/components/organisms/app-header";
import { ProductSearchForm } from "@/features/products/components/organisms/product-search-form";

export const metadata: Metadata = { title: "Novos ingredientes" };

export default function NewIngredientsPage() {
  return (
    <>
      <AppHeader />
      <main className="min-h-[70vh] px-4 pt-7 pb-10 outline-none md:px-8 md:pt-10 md:pb-16">
        <PageHeader
          title="Novos ingredientes"
          description="Busque produtos no Open Food Facts e consulte seu grau de processamento, ingredientes e informações nutricionais."
        />
        <ProductSearchForm />
      </main>
    </>
  );
}
