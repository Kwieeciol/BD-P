import { expect, test } from "@playwright/test"

import { ADMIN, login, logout, newUser, openVenue, register } from "./helpers"

test("zgłoszona opinia znika po akceptacji zgłoszenia przez administratora", async ({
  page,
}) => {
  await register(page, newUser())
  await openVenue(page, "Opole", "Opolski Rożen")

  const review = page.locator('[data-slot="card"]').filter({ hasText: "demo_ania" })
  await review.getByRole("button", { name: "Zgłoś" }).click()
  const reason = review.getByLabel("Powód zgłoszenia")

  await reason.fill("spam")
  await review.getByRole("button", { name: "Wyślij zgłoszenie" }).click()
  expect(await reason.evaluate((el: HTMLTextAreaElement) => el.validity.tooShort)).toBe(true)

  await reason.fill("Obraźliwy komentarz, proszę o usunięcie.")
  await review.getByRole("button", { name: "Wyślij zgłoszenie" }).click()
  await expect(page.getByText("Dziękujemy, zgłoszenie trafi do moderacji.")).toBeVisible()
  await logout(page)

  await login(page, ADMIN.email, ADMIN.password)
  await page.getByRole("link", { name: "Panel administratora" }).click()
  const report = page.getByRole("row").filter({ hasText: "Obraźliwy komentarz" })
  await expect(report).toContainText("Opolski Rożen")
  await expect(report).toContainText("Oczekujące")
  await report.getByRole("button", { name: "Zaakceptuj" }).click()
  await expect(report).toHaveCount(0)

  await openVenue(page, "Opole", "Opolski Rożen")
  await expect(page.getByRole("heading", { name: "Opinie (5)" })).toBeVisible()
  await expect(page.locator('[data-slot="card"]').filter({ hasText: "demo_ania" })).toHaveCount(0)
})

test("dezaktywowany użytkownik nie może się zalogować", async ({ page }) => {
  const user = newUser()
  await register(page, user)
  await logout(page)

  await login(page, ADMIN.email, ADMIN.password)
  await page.getByRole("link", { name: "Panel administratora" }).click()
  await page.getByRole("tab", { name: "Użytkownicy" }).click()
  await page.getByLabel("Szukaj użytkowników").fill(user.email)
  const row = page.getByRole("row").filter({ hasText: user.email })
  await row.getByRole("button", { name: "Dezaktywuj" }).click()
  await expect(row).toContainText("Nieaktywny")
  await logout(page)

  await login(page, user.email, user.password)
  await expect(page.getByText("To konto zostało dezaktywowane.")).toBeVisible()
})

test("administrator zmienia rolę użytkownika", async ({ page }) => {
  const user = newUser()
  await register(page, user)
  await logout(page)

  await login(page, ADMIN.email, ADMIN.password)
  await page.getByRole("link", { name: "Panel administratora" }).click()
  await page.getByRole("tab", { name: "Użytkownicy" }).click()
  await page.getByLabel("Szukaj użytkowników").fill(user.email)
  await page.getByLabel(`Rola użytkownika ${user.name}`).selectOption("owner")

  await page.reload()
  await page.getByRole("tab", { name: "Użytkownicy" }).click()
  await page.getByLabel("Szukaj użytkowników").fill(user.email)
  await expect(page.getByLabel(`Rola użytkownika ${user.name}`)).toHaveValue("owner")
})

test("zwykły użytkownik nie ma dostępu do panelu administratora", async ({ page }) => {
  await register(page, newUser())

  await expect(page.getByRole("link", { name: "Panel administratora" })).toHaveCount(0)
  await page.goto("/admin")
  await expect(page.getByRole("tab", { name: "Zgłoszenia" })).toHaveCount(0)
})
