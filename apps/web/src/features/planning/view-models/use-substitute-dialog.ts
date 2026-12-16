import { emojiAlimento } from "../model/food-display";
import type { SubstitutoAlimento } from "../model/planning.types";

import type { SubstituteDialogState } from "./use-planning-workspace";

interface SubstituteDialogPresentation {
  originalEmoji: string;
  options: (SubstitutoAlimento & { emoji: string })[];
}

export function useSubstituteDialog(
  state: SubstituteDialogState | null,
): SubstituteDialogPresentation {
  return {
    originalEmoji: state?.resultado
      ? emojiAlimento(state.resultado.original.alimento, state.grupo)
      : "🍽️",
    options: (state?.resultado?.substitutos ?? []).map((option) => ({
      ...option,
      emoji: emojiAlimento(option.nome, state?.grupo ?? ""),
    })),
  };
}
