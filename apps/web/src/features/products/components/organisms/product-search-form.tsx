"use client";

import { Search } from "lucide-react";
import { useActionState, useState } from "react";

import { Button } from "@/components/atoms/button";
import { Card } from "@/components/atoms/card";
import { Input } from "@/components/atoms/input";
import { Label } from "@/components/atoms/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/atoms/select";
import { searchProductsAction } from "@/features/products/actions/search-products.action";
import { ProductSearchResults } from "@/features/products/components/organisms/product-search-results";

export function ProductSearchForm() {
  const [query, setQuery] = useState("");
  const [nova, setNova] = useState("all");
  const [nutrition, setNutrition] = useState("all");
  const [state, action, isPending] = useActionState(searchProductsAction, { status: "idle" });

  return (
    <div className="space-y-6">
      <Card className="p-4 sm:p-5">
        <form
          action={action}
          role="search"
          aria-label="Buscar produtos no Open Food Facts"
          className="space-y-2"
        >
          <div className="grid gap-2">
            <Label htmlFor="product-query">Nome ou marca</Label>
            <Input
              id="product-query"
              name="query"
              type="search"
              placeholder="Ex.: aveia ou Nutella"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              required
              minLength={2}
              maxLength={100}
              readOnly={isPending}
              aria-invalid={state.status === "invalid"}
              aria-describedby={state.status === "invalid" ? "product-query-error" : undefined}
            />
          </div>
          <div className="grid items-end gap-3 sm:grid-cols-2 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)_auto]">
            <div className="grid min-w-0 gap-2">
              <Label htmlFor="product-nova">Classificação NOVA</Label>
              <Select name="nova" value={nova} onValueChange={setNova} disabled={isPending}>
                <SelectTrigger id="product-nova" className="cursor-pointer">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all" className="cursor-pointer">
                    Qualquer disponibilidade
                  </SelectItem>
                  <SelectItem value="with" className="cursor-pointer">
                    Com NOVA
                  </SelectItem>
                  <SelectItem value="without" className="cursor-pointer">
                    Sem NOVA
                  </SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="grid min-w-0 gap-2">
              <Label htmlFor="product-nutrition">Tabela nutricional</Label>
              <Select
                name="nutrition"
                value={nutrition}
                onValueChange={setNutrition}
                disabled={isPending}
              >
                <SelectTrigger id="product-nutrition" className="cursor-pointer">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all" className="cursor-pointer">
                    Qualquer disponibilidade
                  </SelectItem>
                  <SelectItem value="with" className="cursor-pointer">
                    Com dados nutricionais
                  </SelectItem>
                  <SelectItem value="without" className="cursor-pointer">
                    Sem dados nutricionais
                  </SelectItem>
                </SelectContent>
              </Select>
            </div>
            <Button
              type="submit"
              disabled={isPending}
              className="cursor-pointer justify-self-start"
            >
              <Search size={17} aria-hidden="true" />
              {isPending ? "Buscando…" : "Buscar"}
            </Button>
          </div>
          {!isPending && state.status === "invalid" && (
            <p id="product-query-error" role="alert" className="text-destructive text-sm">
              Digite de 2 a 100 caracteres.
            </p>
          )}
        </form>
      </Card>
      <ProductSearchResults state={state} action={action} isPending={isPending} />
    </div>
  );
}
