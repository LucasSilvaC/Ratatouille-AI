import { cleanup, render } from "@testing-library/react";
import { afterEach, expect, it } from "vitest";

import { BouncingPlate } from "@/features/planning/components/atoms/bouncing-plate";

afterEach(cleanup);

it("puts the first food in the middle and rings the others, up to six, hidden from assistive tech", () => {
  const { container } = render(
    <BouncingPlate emojis={["🥚", "🍚", "🫘", "🥬", "🍅", "🥕", "🍞"]} />,
  );

  const plate = container.firstElementChild!;
  expect(plate).toHaveAttribute("aria-hidden", "true");

  const foods = [...plate.querySelectorAll(".bouncing-plate__food")];
  expect(foods.map((food) => food.textContent)).toEqual(["🥚", "🍚", "🫘", "🥬", "🍅", "🥕"]);
  expect(foods[0]).toHaveClass("bouncing-plate__food--center");

  const slots = [...plate.querySelectorAll<HTMLElement>(".bouncing-plate__slot")];
  expect(slots[0]!.style.getPropertyValue("--radius")).toBe("0px");
  expect(slots.slice(1).map((slot) => slot.style.getPropertyValue("--angle"))).toEqual([
    "0deg",
    "72deg",
    "144deg",
    "216deg",
    "288deg",
  ]);
});

it("centers a single food", () => {
  const { container } = render(<BouncingPlate emojis={["🍌"]} />);
  const slot = container.querySelector<HTMLElement>(".bouncing-plate__slot")!;
  expect(slot.style.getPropertyValue("--radius")).toBe("0px");
});
