"use client";

import { createContext, useContext } from "react";

import * as serverActions from "@/features/planning/actions/planning.action";

export type PlanningActions = Pick<
  typeof serverActions,
  | "loadPlanningWorkspaceAction"
  | "saveProfileAction"
  | "generateWeekAction"
  | "chooseMealOptionAction"
  | "loadSubstitutesAction"
  | "swapIngredientAction"
  | "deleteDayAction"
  | "loadPlanningPreferencesAction"
  | "applyPlanningPreferenceAction"
>;

export interface PlanningRuntime {
  actions: PlanningActions;
  basePath: string;
  isDemo: boolean;
}

export const PlanningRuntimeContext = createContext<PlanningRuntime>({
  actions: {
    loadPlanningWorkspaceAction: (...args) => serverActions.loadPlanningWorkspaceAction(...args),
    saveProfileAction: (...args) => serverActions.saveProfileAction(...args),
    generateWeekAction: (...args) => serverActions.generateWeekAction(...args),
    chooseMealOptionAction: (...args) => serverActions.chooseMealOptionAction(...args),
    loadSubstitutesAction: (...args) => serverActions.loadSubstitutesAction(...args),
    swapIngredientAction: (...args) => serverActions.swapIngredientAction(...args),
    deleteDayAction: (...args) => serverActions.deleteDayAction(...args),
    loadPlanningPreferencesAction: (...args) =>
      serverActions.loadPlanningPreferencesAction(...args),
    applyPlanningPreferenceAction: (...args) =>
      serverActions.applyPlanningPreferenceAction(...args),
  },
  basePath: "",
  isDemo: false,
});

export function usePlanningRuntime(): PlanningRuntime {
  return useContext(PlanningRuntimeContext);
}
