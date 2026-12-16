"use client";

import { createContext, useContext, useEffect, useState } from "react";

import { getTodayIso } from "@/features/planning/model/guardian-preview";
import type { InitialWorkspaceInput } from "@/features/planning/view-models/use-planning-workspace";
import type { createDemoRepository } from "@/features/planning-demo/model/demo-repository";

type DemoRepository = ReturnType<typeof createDemoRepository>;
interface DemoSession {
  repository: DemoRepository | null;
  revision: number;
  error: string;
  reset: () => void;
}

export const DemoRepositoryContext = createContext<DemoRepository | null>(null);

export function useDemoRepository(): DemoRepository {
  const repository = useContext(DemoRepositoryContext);
  if (!repository) throw new Error("A demonstração ainda não foi carregada.");
  return repository;
}

export function useDemoPageInput(): { initialData: InitialWorkspaceInput; today: string } {
  const repository = useDemoRepository();
  return { initialData: { ok: true, data: repository.load() }, today: getTodayIso() };
}

export function useDemoSession(): DemoSession {
  const [repository, setRepository] = useState<DemoRepository | null>(null);
  const [revision, setRevision] = useState(0);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    void import("@/features/planning-demo/model/demo-repository")
      .then(({ createDemoRepository }) => {
        if (!cancelled) setRepository(createDemoRepository(window.localStorage));
      })
      .catch(() => {
        if (!cancelled)
          setError(
            "Não foi possível abrir a demonstração. Confira a conexão e permita o armazenamento local neste navegador.",
          );
      });
    return () => {
      cancelled = true;
    };
  }, []);

  function reset() {
    if (!repository) return;
    try {
      repository.reset();
      setRevision((current) => current + 1);
      setError("");
    } catch {
      setError("Não foi possível reiniciar a demonstração. Confira o armazenamento do navegador.");
    }
  }

  return { repository, revision, error, reset };
}
