import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";

import { Button } from "@/components/atoms/button";

afterEach(cleanup);

it("blocks repeated activation while loading and restores the original action afterward", () => {
  const onClick = vi.fn();
  const { rerender, container } = render(
    <Button variant="mouse" loading loadingLabel="Salvando…" onClick={onClick}>
      Salvar
    </Button>,
  );
  const button = screen.getByRole("button", { name: "Salvando…" });
  expect(button).toBeDisabled();
  expect(button).toHaveAttribute("aria-busy", "true");
  expect(container.querySelector("svg")).toHaveAttribute("aria-hidden", "true");
  fireEvent.click(button);
  expect(onClick).not.toHaveBeenCalled();
  rerender(
    <Button variant="mouse" onClick={onClick}>
      Salvar
    </Button>,
  );
  fireEvent.click(screen.getByRole("button", { name: "Salvar" }));
  expect(onClick).toHaveBeenCalledOnce();
  expect(container.querySelector("svg")).toBeNull();
});

it("preserves native disabled, submit and accessible-name properties", () => {
  render(
    <Button variant="mouse" loading disabled type="submit" aria-label="Salvar perfil">
      Salvar
    </Button>,
  );
  expect(screen.getByRole("button", { name: "Salvar perfil" })).toHaveAttribute("type", "submit");
  expect(screen.getByRole("button")).toBeDisabled();
});
