import { expect, test } from "@playwright/test"

import { login, logout, newUser, register } from "./helpers"

test("rejestracja, wylogowanie i ponowne logowanie", async ({ page }) => {
  const user = newUser()

  await register(page, user)
  await logout(page)
  await login(page, user.email, user.password)

  await expect(page.locator("header").getByRole("link", { name: user.name })).toBeVisible()
})

test("rejestracja na zajęty e-mail pokazuje błąd", async ({ page }) => {
  const user = newUser()
  await register(page, user)
  await logout(page)

  await page.goto("/register")
  await page.getByLabel("E-mail").fill(user.email)
  await page.getByLabel("Nazwa użytkownika").fill(newUser().name)
  await page.getByLabel("Hasło").fill(user.password)
  await page.getByRole("button", { name: "Zarejestruj się" }).click()

  await expect(page.getByText("Konto z tym adresem e-mail już istnieje.")).toBeVisible()
})

test("logowanie złym hasłem pokazuje błąd", async ({ page }) => {
  await login(page, "demo.ania@example.com", "zle-haslo")

  await expect(page.getByText("Nieprawidłowy e-mail lub hasło.")).toBeVisible()
  await expect(page).toHaveURL(/\/login$/)
})

test("formularz rejestracji nie przepuszcza za krótkiego hasła", async ({ page }) => {
  await page.goto("/register")
  await page.getByLabel("E-mail").fill(newUser().email)
  await page.getByLabel("Nazwa użytkownika").fill(newUser().name)
  await page.getByLabel("Hasło").fill("krotkie")
  await page.getByRole("button", { name: "Zarejestruj się" }).click()

  await expect(page).toHaveURL(/\/register$/)
  const tooShort = await page
    .getByLabel("Hasło")
    .evaluate((input: HTMLInputElement) => input.validity.tooShort)
  expect(tooShort).toBe(true)
})
