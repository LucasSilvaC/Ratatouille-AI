import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { MealDayPicker } from "@/features/planning/components/molecules/meal-day-picker";
import { classificarRefeicoes } from "@/features/planning/model/catalog";

afterEach(cleanup);

describe("classificarRefeicoes", () => {
  it("accepts only the 3 main meals or all 5, in any order", () => {
    expect(classificarRefeicoes(["jantar", "cafe", "almoco"])).toBe("principais");
    expect(classificarRefeicoes(["cafe", "lanche_manha", "almoco", "lanche_tarde", "jantar"])).toBe(
      "completas",
    );
    expect(classificarRefeicoes(["cafe", "lanche_manha", "almoco", "jantar"])).toBe("incompleto");
    expect(classificarRefeicoes([])).toBe("incompleto");
  });
});

describe("MealDayPicker", () => {
  it("keeps each meal as a named checkbox and toggles it", async () => {
    const user = userEvent.setup();
    const onChange = vi.fn();
    render(<MealDayPicker selected={["cafe", "almoco", "jantar"]} onChange={onChange} />);

    expect(screen.getByRole("checkbox", { name: "Almoço" })).toBeChecked();
    expect(screen.getByRole("checkbox", { name: "Lanche da manhã" })).not.toBeChecked();
    expect(screen.getByRole("button", { name: "3 refeições" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );

    await user.click(screen.getByRole("checkbox", { name: "Lanche da manhã" }));
    expect(onChange).toHaveBeenLastCalledWith(["cafe", "almoco", "jantar", "lanche_manha"]);
  });

  it("fills a whole plan from the shortcuts and flags an incomplete day", async () => {
    const user = userEvent.setup();
    const onChange = vi.fn();
    render(<MealDayPicker selected={["cafe", "lanche_manha"]} onChange={onChange} />);

    expect(screen.getByText(/Escolha as 3 refeições principais ou as 5/)).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "5 refeições" }));
    expect(onChange).toHaveBeenLastCalledWith([
      "cafe",
      "lanche_manha",
      "almoco",
      "lanche_tarde",
      "jantar",
    ]);
  });

  it("disables every meal while the form is busy", () => {
    render(<MealDayPicker selected={[]} onChange={vi.fn()} disabled />);
    for (const checkbox of screen.getAllByRole("checkbox")) expect(checkbox).toBeDisabled();
  });
});
