import { expect, test } from "@playwright/test";

const api = "http://127.0.0.1:8101";
const access = `test.${Buffer.from(JSON.stringify({ user_id: 1 })).toString("base64url")}.test`;

test.beforeEach(async ({ context, request }) => {
  await request.post(`${api}/__test__/reset`);
  await context.addCookies([
    { name: "ratatouille_access", value: access, url: "http://127.0.0.1:3101", httpOnly: true },
    {
      name: "ratatouille_refresh",
      value: "test-refresh",
      url: "http://127.0.0.1:3101",
      httpOnly: true,
    },
  ]);
});

test("saved Guardian analysis preserves canonical status, sources and stale edits", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto("/formulario");
  await expect(page.getByRole("heading", { name: "Análise do seu perfil" })).toBeVisible();
  await expect(page.getByText("COM_CUIDADOS — Planejamento com cuidados")).toBeVisible();
  await expect(
    page.getByText("Status público do cadastro: PARCIAL. Resultado salvo no servidor."),
  ).toBeVisible();
  await page.getByText("Fontes e evidências da análise").click();
  await expect(page.getByText("Política alimentar de teste — página 2")).toBeVisible();
  await page.getByLabel("Nome", { exact: true }).fill("Ana editada");
  await expect(page.getByText(/A análise salva está desatualizada/)).toBeVisible();
  await page.getByRole("button", { name: "Salvar perfil", exact: true }).click();
  await expect(page.getByText(/A análise salva está desatualizada/)).toBeHidden();
  await page.reload();
  await expect(page.getByLabel("Nome", { exact: true })).toHaveValue("Ana editada");
  const overflow = await page.evaluate(() => ({
    width: innerWidth,
    scroll: document.documentElement.scrollWidth,
    elements: [...document.querySelectorAll("body *")]
      .filter((element) => element.getBoundingClientRect().right > innerWidth + 1)
      .slice(0, 8)
      .map((element) => ({
        tag: element.tagName,
        className: element.className,
        text: element.textContent?.slice(0, 60),
      })),
  }));
  await page.screenshot({ path: test.info().outputPath("profile.png"), fullPage: true });
  expect(overflow.scroll, JSON.stringify(overflow)).toBeLessThanOrEqual(overflow.width);
  expect(errors).toEqual([]);
});

test("preferences review is keyboard accessible, cancellation is inert and confirmed changes survive reload", async ({
  page,
  request,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto("/#semana");
  const trigger = page.getByRole("button", { name: "Ajustar minhas preferências", exact: true });
  await trigger.click();
  const panel = page.getByRole("dialog", { name: "Ajustar minhas preferências" });
  await expect(panel.getByRole("heading", { name: "Preferências ativas" })).toBeVisible();
  await expect(panel.getByText(/Restrição obrigatória do Guardião/)).toBeVisible();
  await panel.getByText("Consultar metas e faixas nutricionais").click();
  await expect(panel.getByText("Meta: 50%. Faixa: 45% a 65%.")).toBeVisible();
  for (let index = 0; index < 12; index += 1) {
    await page.keyboard.press("Tab");
    expect(
      await page.evaluate(() => Boolean(document.activeElement?.closest('[role="dialog"]'))),
    ).toBe(true);
  }
  await page.keyboard.press("Escape");
  await expect(panel).toBeHidden();
  await expect(trigger).toBeFocused();
  await trigger.click();
  await panel.getByLabel("Alimento (obrigatório)", { exact: true }).fill("banana");
  await panel.getByRole("button", { name: "Revisar alteração" }).click();
  await expect(panel.getByRole("region", { name: "Revisão da preferência" })).toBeFocused();
  await panel.getByRole("button", { name: "Cancelar alteração" }).click();
  await expect(panel.getByLabel("Alimento (obrigatório)", { exact: true })).toBeFocused();
  const canceled = await (await request.get(`${api}/__test__/state`)).json();
  expect(canceled.mutations).toBe(0);
  expect(canceled.generations).toBe(0);
  await panel.getByRole("button", { name: "Revisar alteração" }).click();
  await panel.getByRole("button", { name: "Aplicar preferência" }).click();
  await expect(panel.getByText(/banana — Preferência pessoal: veto/)).toBeVisible();
  const applied = await (await request.get(`${api}/__test__/state`)).json();
  expect(applied.mutations).toBe(1);
  expect(applied.generations).toBe(0);
  await panel.getByRole("button", { name: "Fechar preferências" }).click();
  await expect(page.getByText(/Este dia está desatualizado após mudanças/)).toBeVisible();
  await page.reload();
  await trigger.click();
  await expect(panel.getByText(/banana — Preferência pessoal: veto/)).toBeVisible();
  await expect(panel.getByText(/Restrição obrigatória do Guardião/)).toBeVisible();
  expect(await panel.evaluate((element) => element.scrollWidth <= element.clientWidth)).toBe(true);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  await panel.getByRole("button", { name: "Fechar preferências" }).click();
  await page.getByRole("button", { name: "Regenerar este dia com minhas preferências" }).click();
  const review = page.getByRole("dialog", { name: "Preparar planejamento do dia?" });
  await review.getByRole("button", { name: "Cancelar", exact: true }).click();
  expect((await (await request.get(`${api}/__test__/state`)).json()).generations).toBe(0);
  await page.getByRole("button", { name: "Regenerar este dia com minhas preferências" }).click();
  await review.getByRole("button", { name: "Gerar somente este dia" }).click();
  await expect(page.getByText(/Este dia está desatualizado após mudanças/)).toBeHidden();
  expect((await (await request.get(`${api}/__test__/state`)).json()).generations).toBe(1);
  expect(errors).toEqual([]);
});
