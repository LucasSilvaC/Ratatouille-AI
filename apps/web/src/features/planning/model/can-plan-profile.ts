import type { PerfilPlanejador } from "./planning.types";

export function canPlanProfile(profile: PerfilPlanejador | null | undefined): boolean {
  if (!profile?.entrada) return false;
  const { avaliacao } = profile;
  const status = avaliacao.status_guardiao ?? avaliacao.guardiao?.status_atendimento;
  return (
    avaliacao.status !== "BLOQUEIA" &&
    avaliacao.pendencias.length === 0 &&
    avaliacao.bloqueios.length === 0 &&
    (!status || status === "PERMITIDO" || status === "COM_CUIDADOS")
  );
}
