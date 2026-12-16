import { act, cleanup, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";

import { LoadingIndicator } from "@/components/molecules/loading-indicator";

beforeEach(() => {
  vi.useFakeTimers();
  vi.stubGlobal("matchMedia", () => ({
    matches: false,
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
  }));
});
afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

it("changes the scene and its accessible message without repeating the current activity", () => {
  vi.spyOn(Math, "random").mockReturnValue(0);
  const { unmount } = render(<LoadingIndicator variant="scene" />);
  expect(screen.getByRole("status")).toHaveTextContent("Indo à feira buscar ingredientes…");
  act(() => {
    vi.advanceTimersByTime(4000);
  });
  expect(screen.getByRole("status")).toHaveTextContent("Enchendo a semana de ideias");
  unmount();
  expect(vi.getTimerCount()).toBe(0);
  vi.restoreAllMocks();
});

it("pauses activity changes while the tab is hidden and resumes when visible", () => {
  vi.spyOn(Math, "random").mockReturnValue(0);
  const hidden = vi.spyOn(document, "hidden", "get").mockReturnValue(false);
  render(<LoadingIndicator variant="scene" />);
  act(() => {
    hidden.mockReturnValue(true);
    document.dispatchEvent(new Event("visibilitychange"));
    vi.advanceTimersByTime(12000);
  });
  expect(screen.getByRole("status")).toHaveTextContent("Indo à feira buscar ingredientes…");
  act(() => {
    hidden.mockReturnValue(false);
    document.dispatchEvent(new Event("visibilitychange"));
    vi.advanceTimersByTime(4000);
  });
  expect(screen.getByRole("status")).toHaveTextContent("Enchendo a semana de ideias…");
});

it("keeps the caller's message and a static compact pose when motion is reduced", () => {
  vi.stubGlobal("matchMedia", () => ({
    matches: true,
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
  }));
  render(<LoadingIndicator variant="single" compact message="Salvando perfil…" />);
  act(() => {
    vi.advanceTimersByTime(12000);
  });
  expect(screen.getByRole("status")).toHaveTextContent("Salvando perfil…");
  expect(vi.getTimerCount()).toBe(0);
});
