import type { PlanejamentoDiario, RefeicaoChave } from "./planning.types";

export const calendarMeals: { key: RefeicaoChave; label: string; tint: string }[] = [
  { key: "cafe_da_manha", label: "Café da manhã", tint: "bg-warning-soft" },
  { key: "almoco", label: "Almoço", tint: "bg-herb-soft" },
  { key: "lanche", label: "Lanche", tint: "bg-primary-soft" },
  { key: "jantar", label: "Jantar", tint: "bg-muted" },
];

export function calendarDate(iso: string): Date {
  return new Date(`${iso}T12:00:00`);
}

export function calendarIso(date: Date): string {
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;
}

export function dateLabel(iso: string, options: Intl.DateTimeFormatOptions): string {
  return new Intl.DateTimeFormat("pt-BR", { ...options, timeZone: "UTC" }).format(
    new Date(`${iso}T12:00:00Z`),
  );
}

export function mealPreview(day: PlanejamentoDiario | undefined, key: RefeicaoChave) {
  const meal = day?.refeicoes[key];
  const option = meal?.opcoes[meal.posicao_escolhida ?? 0];
  const unavailable = !!meal && (meal.sem_opcoes_seguras || !option);
  const stale = !!day?.precisa_revalidacao;
  return {
    key,
    meal,
    stale,
    title: stale
      ? "Revisar perfil"
      : unavailable
        ? "Sem opção segura"
        : option?.itens.map((item) => item.alimento).join(", ") || "Sem refeição",
    option: stale || unavailable ? undefined : option,
    unavailable,
    chosen: meal?.posicao_escolhida !== null && meal?.posicao_escolhida !== undefined,
  };
}
