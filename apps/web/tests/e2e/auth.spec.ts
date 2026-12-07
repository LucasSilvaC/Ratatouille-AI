import { readdir, readFile } from "node:fs/promises";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

test("visitantes chegam ao login ao abrir qualquer rota protegida", async ({ page }) => {
  for (const route of [
    "/",
    "/formulario",
    "/ingredientes",
    "/novos-ingredientes",
    "/api/health",
    "/desconhecida",
  ]) {
    await page.goto(route);
    await expect(page).toHaveURL(/\/login$/);
  }
  await expect(page.getByRole("button", { name: "Entrar", exact: true })).toBeVisible();
  await page.getByRole("link", { name: "Criar conta" }).click();
  await expect(page.getByRole("heading", { name: "Crie sua conta." })).toBeVisible();
});

test("a recuperação de senha usa o mesmo layout do login", async ({ page }) => {
  await page.goto("/login");
  await page.getByRole("link", { name: "Esqueci a senha" }).click();
  await expect(page).toHaveURL(/\/redefinir-senha$/);
  const card = page.locator(".kitchen-entry__card");
  await expect(card.getByRole("heading", { name: "Redefina sua senha." })).toBeVisible();
  await expect(card.getByLabel("E-mail")).toHaveAttribute("placeholder", "voce@exemplo.com");
  await card.getByRole("link", { name: "Voltar para entrar" }).click();
  await expect(page).toHaveURL(/\/login$/);
});

test("cadastro, login, renovação e recuperação funcionam com o Django", async ({
  page,
  context,
}) => {
  const mailDir = process.env.AUTH_E2E_MAIL_DIR;
  test.skip(!mailDir, "Requer a API Django local e a caixa de e-mails de teste.");
  if (!mailDir) return;

  const username = `web-auth-${crypto.randomUUID()}`;
  const email = `${username}@example.com`;
  const password = "Pimenta-357!Jabuticaba";
  const newPassword = "Caju-942!Manjericao";

  await page.goto("/cadastro");
  await page.getByLabel("Nome de usuário").fill(username);
  await page.getByLabel("E-mail").fill(email);
  await page.getByLabel("Senha", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Criar conta" }).click();
  await expect(page.getByRole("status")).toContainText("Conta criada.");

  await page.getByLabel("Nome de usuário").fill(username);
  await page.getByLabel("Senha", { exact: true }).fill("senha errada");
  await page.getByRole("button", { name: "Entrar", exact: true }).click();
  await expect(page.locator("form").getByRole("alert")).toHaveText(
    "Nome de usuário ou senha incorretos.",
  );
  await page.getByLabel("Senha", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Entrar", exact: true }).click();
  await expect(page).toHaveURL(/\/$/);
  await expect(page.getByRole("heading", { name: "Sua alimentação, do seu jeito." })).toBeVisible();
  await page.getByRole("link", { name: "Formulário alimentar" }).click();
  await expect(page).toHaveURL(/\/formulario$/);
  await expect(page.getByLabel("Nome", { exact: true })).toBeVisible();
  await page.getByRole("link", { name: "RatatouilleAI, início" }).click();
  await page.getByRole("link", { name: "Novos ingredientes" }).click();
  await expect(page).toHaveURL(/\/novos-ingredientes$/);
  await expect(page.getByRole("heading", { name: "Novos ingredientes" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Sair da conta" })).toBeVisible();

  const sessionCookies = (await context.cookies()).filter(({ name }) =>
    name.startsWith("ratatouille_"),
  );
  expect(sessionCookies).toHaveLength(2);
  expect(sessionCookies.every(({ httpOnly, sameSite }) => httpOnly && sameSite === "Lax")).toBe(
    true,
  );
  await context.clearCookies({ name: "ratatouille_access" });
  await page.goto("/");
  await expect(page).toHaveURL(/\/$/);
  await expect(page.getByRole("heading", { name: "Sua alimentação, do seu jeito." })).toBeVisible();
  expect((await context.cookies()).some(({ name }) => name === "ratatouille_access")).toBe(true);
  expect((await page.goto("/conta"))?.status()).toBe(404);
  expect((await page.goto("/componentes"))?.status()).toBe(404);

  await page.goto("/redefinir-senha");
  await page.getByLabel("E-mail").fill(email);
  await page.getByRole("button", { name: "Enviar link" }).click();
  await expect(page.getByRole("heading", { name: "Confira seu e-mail" })).toBeVisible();

  const messages = await Promise.all(
    (await readdir(mailDir)).map((file) => readFile(join(mailDir, file), "utf8")),
  );
  const message = messages
    .map((body) => body.replace(/=\r?\n/g, ""))
    .find((body) => body.includes(email));
  const resetURL = message?.match(/^https?:\/\/[^\s]+\/api\/redefinir_senha\/[^\s]+/m)?.[0];
  if (!resetURL) throw new Error("O e-mail de redefinição não chegou à caixa de teste.");
  await page.goto(resetURL);
  await page.locator('input[name="new_password1"]').fill(newPassword);
  await page.locator('input[name="new_password2"]').fill(newPassword);
  await page.getByRole("button", { name: "Salvar nova senha" }).click();
  await expect(page.getByRole("heading", { name: "Senha atualizada" })).toBeVisible();

  await page.goto("/");
  await expect(page).toHaveURL(/\/login$/);
  await page.getByLabel("Nome de usuário").fill(username);
  await page.getByLabel("Senha", { exact: true }).fill(newPassword);
  await page.getByRole("button", { name: "Entrar", exact: true }).click();
  await expect(page).toHaveURL(/\/$/);
  await page.getByRole("button", { name: "Sair da conta" }).click();
  await expect(page).toHaveURL(/\/login$/);
  await page.goto("/");
  await expect(page).toHaveURL(/\/login$/);
});
