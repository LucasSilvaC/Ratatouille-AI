import "server-only";

import {
  createPlanningService,
  getWeekRange,
} from "@/server/application/services/planning-service";
import { PlanningApiError } from "@/server/domain/planning/planning-errors";
import { djangoPlanningGateway } from "@/server/infrastructure/services/django-planning-gateway";

export type * from "@/server/domain/planning/planning-types";
export { getWeekRange, PlanningApiError };

export const planningService = createPlanningService(djangoPlanningGateway);
