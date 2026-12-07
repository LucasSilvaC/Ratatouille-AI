import { AppHeader } from "@/components/organisms/app-header";
import { PlanningHome } from "@/features/planning";
import { loadAccountName, loadInitialPlanningWorkspace } from "@/server/planning-loader";

export default async function Home() {
  const today = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Sao_Paulo" }).format(
    new Date(),
  );
  const [username, initialData] = await Promise.all([
    loadAccountName(),
    loadInitialPlanningWorkspace(today),
  ]);

  return (
    <>
      <AppHeader />
      <PlanningHome initialData={initialData} username={username} today={today} />
    </>
  );
}
