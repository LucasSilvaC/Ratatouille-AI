import { cleanup, fireEvent, render } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";

import { FoodBackground } from "@/components/atoms/food-background";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

it("moves ingredients away from the pointer and restores them when it leaves", () => {
  vi.stubGlobal("matchMedia", (query: string) => ({
    matches: query.includes("pointer: fine"),
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
  }));
  vi.stubGlobal("requestAnimationFrame", (callback: FrameRequestCallback) => {
    callback(0);
    return 1;
  });
  vi.stubGlobal("cancelAnimationFrame", vi.fn());
  const { container } = render(
    <section>
      <FoodBackground variant="acai" />
      <button>Continuar</button>
    </section>,
  );
  const surface = container.querySelector("section")!;
  vi.spyOn(surface, "getBoundingClientRect").mockReturnValue({
    x: 0,
    y: 0,
    left: 0,
    top: 0,
    right: 1440,
    bottom: 820,
    width: 1440,
    height: 820,
    toJSON: () => ({}),
  });
  const ingredient = container.querySelector(".peca-ing")!;
  const original = ingredient.getAttribute("transform");
  fireEvent(
    surface,
    new MouseEvent("pointermove", {
      clientX: Number(ingredient.getAttribute("data-x")) + 20,
      clientY: Number(ingredient.getAttribute("data-y")) + 20,
    }),
  );
  expect(ingredient.getAttribute("transform")).not.toBe(original);
  expect(ingredient.getAttribute("transform")).not.toContain("NaN");
  fireEvent.pointerLeave(surface);
  expect(ingredient.getAttribute("transform")).toBe(original);
  expect(container.querySelector("button")).toHaveAccessibleName("Continuar");
});

it.each([
  { reduced: true, fine: true, animated: true, interactive: true },
  { reduced: false, fine: false, animated: true, interactive: true },
  { reduced: false, fine: true, animated: false, interactive: true },
  { reduced: false, fine: true, animated: true, interactive: false },
])("keeps the artwork still when interaction is disabled: %j", (settings) => {
  vi.stubGlobal("matchMedia", (query: string) => ({
    matches: query.includes("reduced-motion") ? settings.reduced : settings.fine,
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
  }));
  const schedule = vi.fn();
  vi.stubGlobal("requestAnimationFrame", schedule);
  vi.stubGlobal("cancelAnimationFrame", vi.fn());
  const { container } = render(
    <section>
      <FoodBackground animated={settings.animated} interactive={settings.interactive} />
    </section>,
  );
  const ingredient = container.querySelector(".peca-ing")!;
  const original = ingredient.getAttribute("transform");
  fireEvent(
    container.querySelector("section")!,
    new MouseEvent("pointermove", {
      clientX: 100,
      clientY: 100,
    }),
  );
  expect(schedule).not.toHaveBeenCalled();
  expect(ingredient.getAttribute("transform")).toBe(original);
});
