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
      <main className="app-main">
        <IngredientCatalogView initialCatalog={initialCatalog} />
      </main>
    </>
  );
}
