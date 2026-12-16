import type { Metadata } from "next";

import { AppHeader } from "@/components/organisms/app-header";
import { IngredientCatalogView, loadIngredientCatalog } from "@/features/ingredients";

export const metadata: Metadata = { title: "Ingredientes" };

export default async function IngredientsPage() {
  const initialCatalog = await loadIngredientCatalog({
    search: "",
    codigo: "",
    classe: "",
    page: 1,
  });

  return (
    <>
      <AppHeader />
      <main className="min-h-[70vh] px-4 pt-7 pb-10 outline-none md:px-8 md:pt-10 md:pb-16">
        <IngredientCatalogView initialCatalog={initialCatalog} />
      </main>
    </>
  );
}
