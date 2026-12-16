export class PlanningApiError extends Error {
  constructor(
    readonly status: number,
    readonly code = "api_error",
    readonly fields: Record<string, string[]> = {},
  ) {
    super(`Erro na API de planejamento (${status}).`);
    this.name = "PlanningApiError";
  }
}
