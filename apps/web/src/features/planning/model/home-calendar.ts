import { GRUPOS_ALIMENTO_MAP } from "./catalog";
import { emojiAlimento, nomeCurtoAlimento } from "./food-display";
import type { PerfilPlanejador, PlanejamentoDiario, RefeicaoChave } from "./planning.types";

export interface CalendarMealSlot {
  key: RefeicaoChave;
  label: string;
  tint: string;
  emoji: string;
  hour: string;
}

export const allCalendarMeals: readonly CalendarMealSlot[] = [
  {
    key: "cafe_da_manha",
    label: "Café da manhã",
    tint: "bg-warning-soft",
    emoji: "☕",
    hour: "7h",
  },
  {
    key: "lanche_da_manha",
    label: "Lanche da manhã",
    tint: "bg-primary-soft",
    emoji: "🍎",
    hour: "10h",
  },
  { key: "almoco", label: "Almoço", tint: "bg-herb-soft", emoji: "🍲", hour: "12h" },
  { key: "lanche", label: "Lanche", tint: "bg-primary-soft", emoji: "🥪", hour: "16h" },
  {
    key: "lanche_da_tarde",
    label: "Lanche da tarde",
    tint: "bg-primary-soft",
    emoji: "🍪",
    hour: "16h",
  },
  { key: "jantar", label: "Jantar", tint: "bg-muted", emoji: "🌙", hour: "20h" },
];

export const calendarMeals: CalendarMealSlot[] = allCalendarMeals.filter(
  (item) => item.key === "cafe_da_manha" || item.key === "almoco" || item.key === "jantar",
);

export function resolveCalendarMeals(
  dias: readonly PlanejamentoDiario[],
  profile?: PerfilPlanejador | null,
): CalendarMealSlot[] {
  const presentKeys = new Set<RefeicaoChave>();
  for (const day of dias) {
    for (const slot of allCalendarMeals) {
      if (day.refeicoes[slot.key]) presentKeys.add(slot.key);
    }
  }
  if (presentKeys.size > 0) {
    return allCalendarMeals.filter((slot) => presentKeys.has(slot.key));
  }
  const profileKeys = profile?.metas?.refeicoes ?? profile?.entrada?.refeicoes;
  if (profileKeys && profileKeys.length > 0) {
    const allowed = new Set<RefeicaoChave>(profileKeys);
    const resolved = allCalendarMeals.filter((slot) => allowed.has(slot.key));
    if (resolved.length > 0) return resolved;
  }
  return calendarMeals;
}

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
  const visible = stale || unavailable ? undefined : option;
  const foods = (visible?.itens ?? []).map((item) => ({
    id: `${item.codigo}-${item.grupo}`,
    emoji: emojiAlimento(item.alimento, item.grupo),
    shortName: nomeCurtoAlimento(item.alimento),
    fullName: item.alimento,
    grams: Math.round(item.gramas),
    swapGroup: GRUPOS_ALIMENTO_MAP[item.grupo],
  }));
  return {
    key,
    meal,
    stale,
    title: stale
      ? "Revisar perfil"
      : unavailable
        ? "Sem opção segura"
        : option?.itens.map((item) => item.alimento).join(", ") || "Sem refeição",
    shortTitle: foods.map((food) => food.shortName).join(" · "),
    foods,
    kcal: visible ? Math.round(visible.totais.energia_kcal) : null,
    option: visible,
    unavailable,
    chosen: meal?.posicao_escolhida !== null && meal?.posicao_escolhida !== undefined,
  };
}

export function addDaysIso(iso: string, days: number): string {
  const date = new Date(`${iso}T12:00:00Z`);
  date.setUTCDate(date.getUTCDate() + days);
  return date.toISOString().slice(0, 10);
}

/** A meal counts as "now" from its usual hour until one hour later. */
const MEAL_WINDOW_MIN = 60;

export interface NextMealPick {
  dateIso: string;
  slot: CalendarMealSlot;
  when: "agora" | "hoje" | "amanha";
  minutesUntil: number;
}

/** Next planned meal from `nowMinutes` (minutes since midnight): today first, then tomorrow. */
export function pickNextMeal(
  slots: readonly CalendarMealSlot[],
  today: PlanejamentoDiario | undefined,
  tomorrow: PlanejamentoDiario | undefined,
  nowMinutes: number,
): NextMealPick | null {
  const startOf = (slot: CalendarMealSlot) => Number.parseInt(slot.hour, 10) * 60;
  if (today) {
    for (const slot of slots) {
      if (!today.refeicoes[slot.key]) continue;
      const start = startOf(slot);
      if (nowMinutes < start)
        return { dateIso: today.data, slot, when: "hoje", minutesUntil: start - nowMinutes };
      if (nowMinutes < start + MEAL_WINDOW_MIN)
        return { dateIso: today.data, slot, when: "agora", minutesUntil: 0 };
    }
  }
  const first = tomorrow && slots.find((slot) => tomorrow.refeicoes[slot.key]);
  if (!tomorrow || !first) return null;
  return {
    dateIso: tomorrow.data,
    slot: first,
    when: "amanha",
    minutesUntil: 24 * 60 - nowMinutes + startOf(first),
  };
}

export function waitLabel(pick: NextMealPick): string {
  if (pick.when === "agora") return "Agora";
  if (pick.when === "amanha") return `Amanhã às ${pick.slot.hour}`;
  const hours = Math.floor(pick.minutesUntil / 60);
  const minutes = pick.minutesUntil % 60;
  if (hours === 0) return `Em ${minutes} min`;
  return minutes === 0 ? `Em ${hours}h` : `Em ${hours}h${String(minutes).padStart(2, "0")}`;
}
