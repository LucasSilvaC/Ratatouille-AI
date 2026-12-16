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

test("home adapts to narrow screens and keeps calendar, meal filters and preferences usable", async ({
  page,
}) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Hoje no seu prato" })).toBeVisible();
  for (const width of [320, 375, 390, 640, 768, 1280]) {
    await page.setViewportSize({ width, height: 844 });
    const header = page.getByRole("banner");
    if (width < 1024) {
      const toggle = header.getByRole("button", { name: "Abrir menu" });
      await expect(toggle).toHaveAttribute("aria-expanded", "false");
      await expect(header.getByRole("navigation")).toBeHidden();
      await toggle.click();
      await expect(header.getByRole("navigation")).toBeVisible();
      await header.getByRole("link", { name: "Ver minha semana" }).focus();
      await page.keyboard.press("Escape");
      await expect(toggle).toBeFocused();
      await toggle.click();
      await header.getByRole("link", { name: "Ver minha semana" }).click();
      await expect(header.getByRole("navigation")).toBeHidden();
    } else {
      await expect(header.getByRole("navigation")).toBeVisible();
      await expect(header.getByRole("button", { name: "Abrir menu" })).toBeHidden();
    }
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(
      true,
    );
    const mobileWeek = page.getByRole("group", { name: "Semana por dia" });
    if (width < 768) {
      await expect(mobileWeek).toBeVisible();
      await expect(mobileWeek.locator("details")).toHaveCount(7);
      await mobileWeek
        .locator("details[open]")
        .getByRole("button", { name: /Abrir detalhes/ })
        .first()
        .click();
      await expect(page.getByRole("heading", { name: "Hoje no seu prato" })).toBeVisible();
    } else {
      await expect(
        page.getByRole("region", { name: "Planejamento semanal", exact: true }),
      ).toBeVisible();
      await expect(mobileWeek).toBeHidden();
    }
    if (width === 1280) {
      await page.evaluate(() => window.scrollTo(0, 0));
      await page.screenshot({ path: test.info().outputPath("home-desktop.png") });
    }
  }
  await page.setViewportSize({ width: 320, height: 640 });
  await page.getByRole("button", { name: "Escolher outra data" }).click();
  await expect(page.locator("#home-month-picker")).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  await page.getByRole("button", { name: "Escolher outra data" }).click();
  await page.getByRole("button", { name: "Almoço", exact: true }).click();
  const selectedDay = page.getByRole("group", { name: "Semana por dia" }).locator("details[open]");
  await expect(selectedDay.getByRole("button", { name: /Abrir detalhes/ })).toHaveCount(1);
  await page.getByRole("button", { name: "Ajustar minhas preferências", exact: true }).click();
  const panel = page.getByRole("dialog", { name: "Ajustar minhas preferências" });
  await expect(panel).toBeVisible();
  expect(await panel.evaluate((element) => element.scrollWidth <= element.clientWidth)).toBe(true);
  await panel.getByRole("button", { name: "Fechar preferências" }).click();
  await page.getByRole("group", { name: "Semana por dia" }).scrollIntoViewIfNeeded();
  await page.screenshot({ path: test.info().outputPath("home-mobile-week.png") });
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.screenshot({ path: test.info().outputPath("home-mobile.png") });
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
  await expect(panel.getByRole("heading", { name: "Fora do seu cardápio" })).toBeVisible();
  await panel.locator("summary").filter({ hasText: "leite" }).click();
  await expect(panel.getByText(/Restrição obrigatória do Guardião/)).toBeVisible();
  const bounds = await panel.boundingBox();
  expect(bounds).not.toBeNull();
  expect(Math.abs(bounds!.x + bounds!.width / 2 - page.viewportSize()!.width / 2)).toBeLessThan(2);
  await page.screenshot({ path: test.info().outputPath("preferences-modal.png") });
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
  await panel.locator("summary").filter({ hasText: "banana" }).click();
  await expect(panel.getByText(/banana — Preferência pessoal: veto/)).toBeVisible();
  const applied = await (await request.get(`${api}/__test__/state`)).json();
  expect(applied.mutations).toBe(1);
  expect(applied.generations).toBe(0);
  await panel.getByRole("button", { name: "Fechar preferências" }).click();
  await expect(page.getByText(/Este dia está desatualizado após mudanças/)).toBeVisible();
  await page.reload();
  await trigger.click();
  await panel.locator("summary").filter({ hasText: "banana" }).click();
  await panel.locator("summary").filter({ hasText: "leite" }).click();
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

test("swaps one food via API, supports other suggestions and cancel, and persists only the chosen meal", async ({
  page,
  request,
}) => {
  await page.goto("/");
  const overview = page.getByRole("region", { name: "Hoje no seu prato" });
  await overview.getByRole("button", { name: /Almoço/ }).click();
  const swap = overview.getByRole("button", { name: "Trocar Maçã" });
  await swap.click();
  const dialog = page.getByRole("dialog");
  await expect(dialog.getByText("Banana", { exact: true })).toBeVisible();
  await expect(dialog.getByText("🍌", { exact: true })).toBeVisible();
  await expect(dialog.getByText(/\d+(?:[.,]\d+)?\s*g\b/)).toHaveCount(0);
  const modalWidth = await dialog.evaluate((element) => element.getBoundingClientRect().width);
  if (page.viewportSize()!.width >= 900) expect(modalWidth).toBeGreaterThan(800);
  else expect(modalWidth).toBeLessThan(page.viewportSize()!.width);
  await dialog.getByRole("button", { name: "Buscar outras opções" }).click();
  await expect(dialog.getByText("Pera", { exact: true })).toBeVisible();
  await expect(dialog.getByText("Banana", { exact: true })).toHaveCount(0);
  await dialog.getByRole("button", { name: "Cancelar" }).click();
  await expect(swap).toBeFocused();
  let state = await (await request.get(`${api}/__test__/state`)).json();
  expect(state.days[0].versao).toBe(1);
  await swap.click();
  await dialog.getByRole("button", { name: "Aplicar troca" }).click();
  await expect(dialog).toBeHidden();
  await expect(overview.getByRole("button", { name: "Trocar Banana" })).toBeVisible();
  state = await (await request.get(`${api}/__test__/state`)).json();
  expect(state.days[0].refeicoes.almoco.opcoes[0].itens[0].alimento).toBe("Banana");
  expect(state.days[0].refeicoes.jantar.opcoes[0].itens[0].alimento).toBe("Maçã");
  expect(state.generations).toBe(0);
  await page.reload();
  await overview.getByRole("button", { name: /Almoço/ }).click();
  await expect(overview.getByRole("button", { name: "Trocar Banana" })).toBeVisible();
  await expect(overview.getByText("110 g", { exact: true })).toHaveCount(0);
});
