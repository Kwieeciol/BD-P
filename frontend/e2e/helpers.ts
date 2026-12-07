import { expect, type Page } from "@playwright/test"

export const ADMIN = { email: "e2e.admin@example.com", password: "e2e12345" }
export const OWNER = { email: "e2e.owner@example.com", password: "e2e12345" }

export type TestUser = { email: string; name: string; password: string }

let counter = 0

export function newUser(): TestUser {
  const id = `${Date.now().toString(36)}${counter++}`
  return { email: `user.${id}@example.com`, name: `user_${id}`, password: "haslo1234" }
}

export async function register(page: Page, user: TestUser) {
  await page.goto("/register")
  await page.getByLabel("E-mail").fill(user.email)
  await page.getByLabel("Nazwa użytkownika").fill(user.name)
  await page.getByLabel("Hasło").fill(user.password)
  await page.getByRole("button", { name: "Zarejestruj się" }).click()
  await expect(page.locator("header").getByRole("link", { name: user.name })).toBeVisible()
}

export async function login(page: Page, email: string, password: string) {
  await page.goto("/login")
  await page.getByLabel("E-mail").fill(email)
  await page.getByLabel("Hasło").fill(password)
  const response = page.waitForResponse((res) => res.url().endsWith("/api/auth/login"))
  await page.getByRole("button", { name: "Zaloguj się" }).click()
  if ((await response).ok()) {
    await expect(page.locator("header").getByRole("button", { name: "Wyloguj" })).toBeVisible()
  }
}

export async function logout(page: Page) {
  const header = page.locator("header")
  await header.getByRole("button", { name: "Wyloguj" }).click()
  await expect(header.getByRole("link", { name: "Zaloguj się" })).toBeVisible()
}

export async function openVenue(page: Page, city: string, venue: string) {
  await page.goto("/")
  await page.getByRole("link", { name: city }).click()
  await page.getByRole("link", { name: venue }).click()
  await expect(page.getByRole("heading", { name: venue })).toBeVisible()
}
