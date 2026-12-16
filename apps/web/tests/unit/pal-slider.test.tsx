import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { PalSlider } from "@/features/planning/components/molecules/pal-slider";
import { faixaPal, percentualPal, valorCentralPal } from "@/features/planning/model/catalog";

afterEach(cleanup);

describe("PAL scale helpers", () => {
  it("maps values onto 0-100 and picks a value inside each band", () => {
    expect(percentualPal(1.4)).toBe(0);
    expect(percentualPal(2.4)).toBe(100);
    expect(percentualPal(9)).toBe(100);
    for (const nome of ["Sedentário", "Leve", "Moderado", "Vigoroso"]) {
      const faixa = [1.4, 1.55, 1.75, 2.2].map(faixaPal).find((f) => f.nome === nome)!;
      expect(faixaPal(valorCentralPal(faixa)).nome).toBe(nome);
    }
  });
});

describe("PalSlider", () => {
  it("shows the band name, never the PAL number", () => {
    render(<PalSlider value={1.55} onChange={vi.fn()} />);

    const slider = screen.getByRole("slider", { name: "Nível de atividade física" });
    expect(slider).toHaveAttribute("aria-valuetext", "Leve");
    expect(screen.getByRole("button", { name: "Leve" })).toHaveAttribute("aria-pressed", "true");
    expect(screen.queryByText(/1[.,]\d{2}/)).not.toBeInTheDocument();
  });

  it("selects a band by tapping it and keeps the exact value when dragging", async () => {
    const user = userEvent.setup();
    const onChange = vi.fn();
    render(<PalSlider value={1.55} onChange={onChange} />);

    await user.click(screen.getByRole("button", { name: "Vigoroso" }));
    expect(faixaPal(onChange.mock.calls[0]![0] as number).nome).toBe("Vigoroso");

    fireEvent.change(screen.getByRole("slider"), { target: { value: "1.83" } });
    expect(onChange).toHaveBeenLastCalledWith(1.83);
  });
});
