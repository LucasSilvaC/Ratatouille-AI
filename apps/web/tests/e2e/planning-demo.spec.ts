import { expect, test } from "@playwright/test";

test("opens from docs, rotates weeks and saves the profile locally without a backend", async ({
  page,
}) => {
  const mutations: string[] = [];
  const errors: string[] = [];
  page.on("request", (request) => {
    if (request.method() === "POST") mutations.push(request.url());
  });
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto("/documentacao");
  await page.getByRole("link", { name: "Ir para o app" }).click();
  await expect(page).toHaveURL(/\/documentacao\/app$/);
  await expect(page.getByRole("heading", { name: "Olá, Lucas!" })).toBeVisible();
  await page.getByRole("button", { name: "Gerar planejamento semanal", exact: true }).click();
  const todayMeals = page.locator("#home-day-overview");
  await expect(todayMeals).toBeVisible();
  const firstMenu = (await todayMeals.textContent()) ?? "";
  await page.getByRole("button", { name: "Gerar outra semana de exemplo" }).click();
  await expect(todayMeals).not.toHaveText(firstMenu);
  const secondMenu = (await todayMeals.textContent()) ?? "";
  await page.reload();
  await expect(todayMeals).toHaveText(secondMenu);
  await page
    .getByRole("navigation", { name: "Navegação da demonstração" })
    .getByRole("link", { name: "Meu perfil alimentar" })
    .click();
  await expect(page.getByLabel("Nome", { exact: true })).toHaveValue("Lucas");
  await page.getByLabel("Nome", { exact: true }).fill("Visitante");
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(
    page.viewportSize()!.width,
  );
  await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
  await page.getByRole("button", { name: "Salvar perfil", exact: true }).click();
  await page.reload();
  await expect(page.getByLabel("Nome", { exact: true })).toHaveValue("Visitante");
  await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
  await page.getByRole("button", { name: "Salvar e gerar semana (7 dias)", exact: true }).click();
  await expect(page).toHaveURL(/\/documentacao\/app\/?#semana$/);
  await expect(page.getByRole("heading", { name: "Olá, Visitante!" })).toBeVisible();
  for (const width of [320, 390, 768, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(
      width,
    );
  }
  await expect(page.getByRole("button", { name: "Reiniciar demonstração" })).toHaveCount(0);
  await expect(page.getByRole("banner")).toContainText("dados de um único usuário experimental");
  expect(mutations).toEqual([]);
  expect(errors).toEqual([]);
  await page.screenshot({ path: test.info().outputPath("demo-home.png"), fullPage: true });
});
